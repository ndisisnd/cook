#!/usr/bin/env python3
"""cook Claude Code hook runner (v1.7.0 Phase 2; parts + custom stacks v1.8.0;
per-part opt-outs v1.9.0).

Claude Code calls this script from the project hooks that `cook_stack.py setup`
writes into `.claude/settings.json`. It reads the hook JSON on stdin, finds the
project through `.cook/stack.lock.json` (walking up from `cwd`), and runs the
resolved commands recorded in the lock. Stdlib only. It never crashes a
session: malformed input, no lock, a missing tool or a timeout all end in
exit 0 with no output or one short note.

Usage
-----
  cook_hook.py pre-edit    PreToolUse on Edit|Write|MultiEdit|NotebookEdit.
                           Denies edits to `.cook/**` (at the repo root and
                           at every part root) and the part's
                           `protectedFiles` (JSON permissionDecision "deny").
  cook_hook.py post-edit   PostToolUse on Edit|Write|MultiEdit. If the file
                           matches a part's `fileGlobs`, runs `lintFile` then
                           `floorFile` (60s each). Failures -> {"decision":
                           "block","reason":...}: the reason is shown to Claude
                           next to the tool result (the edit already happened).
                           Also reports an edit that adds a comment hiding code
                           from the checks (see hidden_checks).
  cook_hook.py stop        Stop. Warn only (D3), never blocks. Runs
                           `typecheck`, `lint`, `floor` and the check-only
                           `format` (v1.9.0; reports, never fixes) per part
                           that had an edit since the last Stop (120s each,
                           in parallel).
                           Problems -> {"systemMessage": ...}, shown to the
                           user. Errors and warnings are counted separately.
                           Skipped when `stop_hook_active`. No tests (D4).
  cook_hook.py entries     Print the settings.json `hooks` block (debugging).

Custom parts (`source: "custom"`, built by setup from the repo's own tools)
run only in the repo they were built for (E4): the lock's / part's `repoIds`
(or legacy `repoId`) must pass `same_repo()` (git id or path id matches, or the
repo is a shallow clone), checked against `repo_ids(root)` computed at most
once per session. Otherwise their commands are skipped with one note per
session; cook parts keep running. `repo_ids()` / `repo_id()` / `same_repo()`
are the single source of the repo identity; cook_stack.py imports them.

Lock v2 (v1.9.0) opt-outs, per part `off` list (v1 locks have none, so they
behave exactly as before):
  hook.pre       no before-edit guard for the part's files (`protectedFiles`).
  guard.configs  the project's own lint/type configs are not guarded: the
                 part's `guardFiles` globs (else GUARD_CONFIG_GLOBS) are left
                 out of `protectedFiles`; files cook created stay protected.
  hook.post      no after-edit check (the part is still marked for Stop).
  hook.stop      no end-of-turn check for the part.
`.cook/**` (repo root and every part root, incl. the lock) is always denied.
Hybrid parts (L3): commands whose lock `origin` is `yours` or `other` get the
same noise handling as custom parts (see run_command).

Output to the agent is short: at most 10 diagnostics, then "…and N more".
`hook_entries()` is the single source of the hook command text; cook_stack.py
imports it. Every cook entry's command contains MARKER ("cook_hook.py").

Shell scripts are not a part: `cook_shell.py on` writes `.cook/shell.json`, and
post-edit then checks each edited script there, with or without a lock.

State (dirty parts, once-per-session notes) lives in a temp dir, never in the
project: $COOK_HOOK_STATE_DIR or <tmp>/cook-hook/. Exit code is always 0.
"""
from __future__ import annotations

import argparse
import fnmatch
import hashlib
import json
import os
import re
import shlex
import signal
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from pathlib import Path

MARKER = "cook_hook.py"
HOOK_PATH = "$HOME/.claude/skills/cook/scripts/cook_hook.py"
LOCK_REL = Path(".cook") / "stack.lock.json"
IMPLICIT_PROTECTED = ".cook/**"
MAX_DIAGS = 10
MAX_LINE = 200
POST_TIMEOUT = 60
STOP_TIMEOUT = 120
SKIP_DIRS = {"node_modules", ".venv", ".git", ".cook"}
EDIT_TOOLS = "Edit|Write|MultiEdit|NotebookEdit"
# End-of-turn checks, in order. `format` is a check-only command (v1.9.0): it is
# reported, never run to fix, and never run per edit.
STOP_COMMANDS = ("typecheck", "lint", "floor", "format")
POST_TOOLS = "Edit|Write|MultiEdit"


# --------------------------------------------------------------- hook entries

def _command(mode: str) -> str:
    return f'H="{HOOK_PATH}"; [ -f "$H" ] || exit 0; python3 "$H" {mode}'


def hook_entries() -> dict:
    """The settings.json `hooks` block cook adds (merge per event, never replace).
    Timeouts are seconds; they sit above the runner's own per-command limits so
    the runner, not Claude Code, decides what a slow tool means."""
    return {
        "PreToolUse": [{"matcher": EDIT_TOOLS, "hooks": [
            {"type": "command", "command": _command("pre-edit"), "timeout": 10}]}],
        "PostToolUse": [{"matcher": POST_TOOLS, "hooks": [
            {"type": "command", "command": _command("post-edit"), "timeout": 2 * POST_TIMEOUT + 20}]}],
        "Stop": [{"hooks": [
            {"type": "command", "command": _command("stop"), "timeout": STOP_TIMEOUT + 30}]}],
    }


def needed_events(parts: list) -> list[str]:
    """Which settings.json events cook must install for these lock parts
    (v1.9.0 opt-outs). PreToolUse always: it carries the `.cook/**` + lock
    protection, which never switches off. PostToolUse while any part has
    `hook.post` OR `hook.stop` on: post-edit is also what marks a part edited
    for Stop. Stop while any part has `hook.stop` on."""
    offs = [part_off(p) for p in parts if isinstance(p, dict)]
    events = ["PreToolUse"]
    if any(not {"hook.post", "hook.stop"} <= off for off in offs):
        events.append("PostToolUse")
    if any("hook.stop" not in off for off in offs):
        events.append("Stop")
    return events


def is_cook_entry(entry: dict) -> bool:
    """True when a settings.json matcher group holds a cook hook (for `remove`)."""
    return any(MARKER in str(h.get("command", "")) for h in entry.get("hooks", []) or [])


# --------------------------------------------------------------------- globs

def _expand_braces(pat: str) -> list[str]:
    m = re.search(r"\{([^{}]*)\}", pat)
    if not m:
        return [pat]
    out: list[str] = []
    for alt in m.group(1).split(","):
        out.extend(_expand_braces(pat[:m.start()] + alt + pat[m.end():]))
    return out


def _match_segs(pat: list[str], path: list[str]) -> bool:
    if not pat:
        return not path
    if pat[0] == "**":
        return any(_match_segs(pat[1:], path[i:]) for i in range(len(path) + 1))
    return bool(path) and fnmatch.fnmatchcase(path[0], pat[0]) and _match_segs(pat[1:], path[1:])


def glob_match(pattern: str, rel: str) -> bool:
    """Match a POSIX relative path against a glob anchored at the part root.
    `*`/`?`/`[..]` stay inside one path segment; `**` spans zero or more
    segments; `{a,b}` alternates; a trailing `/` or `/**` covers everything
    below. `**/*.ts` matches `a.ts` and `src/x/a.ts`; `*.ts` matches only
    root-level files."""
    rel = rel.strip("/")
    for pat in _expand_braces(pattern):
        pat = pat.strip()
        if pat.endswith("/"):
            pat += "**"
        if _match_segs([s for s in pat.strip("/").split("/") if s], rel.split("/")):
            return True
    return False


# ------------------------------------------------------------------- project

def find_lock(start: Path) -> Path | None:
    try:
        cur = start.resolve()
    except OSError:
        return None
    for d in (cur, *cur.parents):
        if (d / LOCK_REL).is_file():
            return d
    return None


def load_lock(root: Path) -> dict | None:
    try:
        lock = json.loads((root / LOCK_REL).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    return lock if isinstance(lock, dict) and isinstance(lock.get("parts"), list) else None


def part_root(root: Path, part: dict) -> Path:
    return (root / str(part.get("root") or ".")).resolve()


def route(root: Path, lock: dict, file: Path) -> tuple[dict, str] | None:
    """The part whose root contains `file` (deepest root wins) and the file's
    path relative to that part root. None when the file is outside every part."""
    best: tuple[int, dict, str] | None = None
    for part in lock["parts"]:
        if not isinstance(part, dict):
            continue
        pr = part_root(root, part)
        try:
            rel = file.relative_to(pr).as_posix()
        except ValueError:
            continue
        depth = len(pr.parts)
        if best is None or depth > best[0]:
            best = (depth, part, rel)
    return (best[1], best[2]) if best else None


def target_path(data: dict) -> Path | None:
    ti = data.get("tool_input")
    if not isinstance(ti, dict):
        return None
    raw = ti.get("file_path") or ti.get("notebook_path") or ti.get("path")
    if not isinstance(raw, str) or not raw:
        return None
    p = Path(raw)
    if not p.is_absolute():
        p = Path(str(data.get("cwd") or os.getcwd())) / p
    return p.resolve()


def project_of(data: dict) -> tuple[Path, dict] | None:
    starts = [data.get("cwd"), os.environ.get("CLAUDE_PROJECT_DIR")]
    for s in starts:
        if isinstance(s, str) and s:
            root = find_lock(Path(s))
            if root:
                lock = load_lock(root)
                return (root, lock) if lock else None
    return None


# ------------------------------------------------------------- repo identity

def _git(resolved: Path, *args: str) -> subprocess.CompletedProcess | None:
    try:
        return subprocess.run(["git", "-C", str(resolved), *args],
                              stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=10,
                              env=dict(os.environ, GIT_OPTIONAL_LOCKS="0", LC_ALL="C"))
    except (OSError, subprocess.SubprocessError, ValueError):
        return None


def repo_ids(root: Path) -> dict:
    """Both identities of the repo at `root` (E4):
    `{"git": "git:…" | None, "path": "path:…", "shallow": bool}`.
    git = "git:" + sha256 of the sorted root-commit hashes
    (`git rev-list --max-parents=0 HEAD`, joined by "\n"), first 16 hex chars:
    clones and forks share it, other repos do not; None without git, without
    commits or on any git error. path = "path:" + sha256(resolved path)[:16].
    shallow = `git rev-parse --is-shallow-repository` says true (a shallow
    clone's root commits are not the real ones). Never raises."""
    try:
        resolved = root.resolve()
    except OSError:
        resolved = root
    proc = _git(resolved, "rev-list", "--max-parents=0", "HEAD")
    roots = sorted({ln.strip() for ln in proc.stdout.splitlines() if ln.strip()}) \
        if proc is not None and proc.returncode == 0 else []
    shallow = False
    if roots:
        sh = _git(resolved, "rev-parse", "--is-shallow-repository")
        shallow = sh is not None and sh.returncode == 0 and sh.stdout.strip() == "true"
    return {"git": "git:" + hashlib.sha256("\n".join(roots).encode()).hexdigest()[:16] if roots else None,
            "path": "path:" + hashlib.sha256(str(resolved).encode()).hexdigest()[:16],
            "shallow": shallow}


def repo_id(root: Path) -> str:
    """One-string identity (v1.8.0 first shape, kept for readers of `repoId`):
    the git id from repo_ids(), else the path id. Never raises."""
    ids = repo_ids(root)
    return ids["git"] or ids["path"]


def _id_str(v) -> str | None:
    return v if isinstance(v, str) and v else None


def ids_match(stored, ids: dict) -> bool:
    """same_repo() against already computed repo_ids()."""
    if isinstance(stored, str):
        want = {_id_str(stored)} - {None}
    elif isinstance(stored, dict):
        want = {_id_str(stored.get("git")), _id_str(stored.get("path"))} - {None}
    else:
        want = set()
    if not want:
        return False  # no stored identity: fail safe
    if ids.get("shallow"):
        return True   # a shallow clone cannot prove its root commits: allow
    return bool(want & ({ids.get("git"), ids.get("path")} - {None}))


def same_repo(stored, root: Path) -> bool:
    """E4: is `root` the repo a stored identity was made for? `stored` is
    `{"git": …, "path": …}` or a legacy `repoId` string. True when the git ids
    match, or the path ids match (setup before the first commit), or the
    current repo is a shallow clone (cannot tell, so allow). A legacy string is
    compared against both current ids. Missing/empty identity -> False. This
    stops accidental reuse of another repo's checks; it is not a security
    boundary."""
    return ids_match(stored, repo_ids(root))


# ------------------------------------------------------------------- state

def _state_file(root: Path) -> Path:
    base = Path(os.environ.get("COOK_HOOK_STATE_DIR") or Path(tempfile.gettempdir()) / "cook-hook")
    return base / (hashlib.sha256(str(root).encode()).hexdigest()[:16] + ".json")


def load_state(root: Path) -> dict:
    try:
        st = json.loads(_state_file(root).read_text(encoding="utf-8"))
        return st if isinstance(st, dict) else {}
    except (OSError, ValueError):
        return {}


def save_state(root: Path, st: dict) -> None:
    f = _state_file(root)
    try:
        f.parent.mkdir(parents=True, exist_ok=True)
        tmp = f.with_suffix(f".{os.getpid()}.tmp")
        tmp.write_text(json.dumps(st), encoding="utf-8")
        os.replace(tmp, f)
    except OSError:
        pass


def note_once(root: Path, session: str, key: str) -> bool:
    """True the first time `key` is seen in this session (so a note is shown once)."""
    st = load_state(root)
    seen = [k for k in st.get("noted", []) if isinstance(k, str)]
    tag = f"{session}:{key}"
    if tag in seen:
        return False
    st["noted"] = (seen + [tag])[-50:]
    save_state(root, st)
    return True


WRONG_REPO_NOTE = ("cook: the custom checks here were made for a different repo; "
                   "run `cook_stack.py setup` again")


def is_custom(part: dict) -> bool:
    return part.get("source") == "custom"


def part_off(part: dict) -> set[str]:
    """Pieces the user switched off for this part (lock v2 `off`). A v1 lock
    part has no `off`, so nothing is off."""
    off = part.get("off")
    return {x for x in off if isinstance(x, str)} if isinstance(off, list) else set()


def command_origin(part: dict) -> dict:
    """Lock v2 `origin` map (`{"lint": "yours", "typecheck": "cook"}`), read
    from the part or from inside its `commands`. Empty when absent."""
    for src in (part.get("origin"), (part.get("commands") or {}).get("origin")
                if isinstance(part.get("commands"), dict) else None):
        if isinstance(src, dict):
            return {k: v for k, v in src.items() if isinstance(k, str) and isinstance(v, str)}
    return {}


def noisy(part: dict, name: str) -> bool:
    """True when `name`'s command is not cook's own (custom part, or a hybrid
    piece whose origin is `yours`/`other`): runner noise is dropped from its
    failure output (L3). `lintFile` falls back to `lint`, `floorFile` to `floor`;
    `typecheck` also answers to the piece name `types`."""
    if is_custom(part):
        return True
    origin = command_origin(part)
    base = name[:-4] if name.endswith("File") else name
    keys = (name, base, "types") if base == "typecheck" else (name, base)
    return next((origin[k] for k in keys if k in origin), None) in ("yours", "other")


# Lint/type config files that belong to the `guard.configs` piece when the lock
# part does not list them itself (`guardFiles`).
GUARD_CONFIG_GLOBS = (
    "eslint.config.*", ".eslintrc", ".eslintrc.*", "tsconfig*.json", "jsconfig*.json",
    "biome.json", "biome.jsonc", ".oxlintrc.json", ".prettierrc", ".prettierrc.*", "prettier.config.*",
    "ruff.toml", ".ruff.toml", "ty.toml", "mypy.ini", ".mypy.ini", "pyrightconfig.json", ".flake8",
    ".golangci.yml", ".golangci.yaml", ".golangci.toml", "clippy.toml", ".clippy.toml", "rustfmt.toml",
    ".rustfmt.toml", "analysis_options.yaml", ".swiftlint.yml", ".swift-format", ".editorconfig",
    ".ktlint", "detekt.yml", "detekt.yaml", "lint.xml")


def guarded_patterns(part: dict) -> list[str]:
    """The part's before-edit globs after its opt-outs: none when `hook.pre` is
    off; without the project's own lint/type configs when `guard.configs` is."""
    off = part_off(part)
    if "hook.pre" in off:
        return []
    pats = [p for p in part.get("protectedFiles") or [] if isinstance(p, str)]
    if "guard.configs" in off:
        own = part.get("guardFiles")
        own = {g for g in own if isinstance(g, str)} if isinstance(own, list) else set(GUARD_CONFIG_GLOBS)
        pats = [p for p in pats if p not in own]
    return pats


def own_config_released(part: dict, rel: str) -> bool:
    """True when the user turned `guard.configs` off and `rel` is one of their
    own configs (`guardFiles`, else the known config names). A wider stack glob
    (e.g. `tsconfig*.json`) must not keep guarding the user's own file. Configs
    cook created are never in `guardFiles`, so they stay guarded."""
    off = part_off(part)
    if "guard.configs" not in off or "hook.pre" in off:
        return False
    own = part.get("guardFiles")
    own = [g for g in own if isinstance(g, str)] if isinstance(own, list) else list(GUARD_CONFIG_GLOBS)
    return any(glob_match(g, rel) for g in own)


def session_repo_ids(root: Path, session: str) -> dict:
    """repo_ids(root), computed at most once per session (cached in the state file)."""
    st = load_state(root)
    cached = st.get("repoIds")
    if isinstance(cached, dict) and cached.get("session") == session and isinstance(cached.get("ids"), dict):
        return cached["ids"]
    ids = repo_ids(root)
    st = load_state(root)  # re-read: git may have taken a moment
    st["repoIds"] = {"session": session, "ids": ids}
    save_state(root, st)
    return ids


def _stored_identity(entry: dict):
    """`repoIds` (dict) when present, else the legacy `repoId` string, else None."""
    ids = entry.get("repoIds")
    if isinstance(ids, dict) and (_id_str(ids.get("git")) or _id_str(ids.get("path"))):
        return ids
    return _id_str(entry.get("repoId"))


def custom_allowed(root: Path, lock: dict, part: dict, session: str) -> bool:
    """E4: a custom part runs only in the repo it was built for. The lock's
    identity and the part's own (`repoIds`, or the legacy `repoId`; whichever
    are present, at least one) must each pass same_repo(). cook parts are
    always allowed and never run git."""
    if not is_custom(part):
        return True
    stored = [x for x in (_stored_identity(lock), _stored_identity(part)) if x]
    if not stored:
        return False
    ids = session_repo_ids(root, session)
    return all(ids_match(x, ids) for x in stored)


# ----------------------------------------------------------------- run + parse

ANSI = re.compile(r"\x1b\[[0-9;?]*[ -/]*[@-~]|\x1b\][^\x07\x1b]*(?:\x07|\x1b\\)|\x1b[@-Z\\-_]")


def strip_ansi(s: str) -> str:
    return ANSI.sub("", s).replace("\r", "")


@dataclass
class Result:
    name: str
    command: str
    rc: int | None = None          # None = timed out or could not start
    output: str = ""
    timed_out: bool = False
    missing: str | None = None     # tool name when the binary is not installed
    diags: list[tuple[str, str]] = field(default_factory=list)  # (severity, text)
    ignored_only: bool = False     # ESLint "File ignored" only
    uv_needed: str | None = None   # uv version spec when the installed uv is too old
    all_dupes: bool = False        # every finding was also reported by the floor

    @property
    def errors(self) -> int:
        return sum(1 for s, _ in self.diags if s == "error")

    @property
    def warnings(self) -> int:
        return sum(1 for s, _ in self.diags if s == "warning")

    @property
    def failed(self) -> bool:
        return (bool(self.rc) and not self.missing and not self.timed_out and not self.ignored_only
                and not self.all_dupes)


def tool_env(project: Path, proot: Path) -> dict:
    env = dict(os.environ)
    extra = []
    for base in dict.fromkeys([proot, project]):
        for sub in ("node_modules/.bin", ".venv/bin"):
            if (base / sub).is_dir():
                extra.append(str(base / sub))
    env["PATH"] = os.pathsep.join(extra + [env.get("PATH", "")])
    env.update({"RUSTUP_AUTO_INSTALL": "0", "NO_COLOR": "1", "FORCE_COLOR": "0", "CLICOLOR": "0", "TERM": "dumb"})
    return env


def run_command(name: str, cmd: str, cwd: Path, env: dict, timeout: int, custom: bool = False) -> Result:
    """Run one check. `custom` (a custom part's command, often `make lint` or a
    package.json script) changes only the no-diagnostics fallback: runner noise
    is dropped and the failure counts as one error (see failure_summary)."""
    res = Result(name=name, command=cmd)
    try:
        proc = subprocess.Popen(cmd, shell=True, cwd=str(cwd), env=env, stdin=subprocess.DEVNULL,
                                stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                start_new_session=True)
    except OSError as e:
        res.missing = cmd.split()[0] if cmd.split() else name
        res.output = str(e)
        return res
    try:
        out, _ = proc.communicate(timeout=timeout)
        res.rc = proc.returncode
    except subprocess.TimeoutExpired:
        try:
            os.killpg(proc.pid, signal.SIGKILL)
        except OSError:
            proc.kill()
        out, _ = proc.communicate()
        res.timed_out = True
    text = strip_ansi(out.decode("utf-8", "replace"))
    for prefix in {str(cwd), os.path.realpath(cwd)}:
        text = text.replace(prefix.rstrip("/") + "/", "")  # absolute paths -> part-relative
    res.output = text
    if res.timed_out:
        return res
    m = RX_UV_OLD.search(res.output)
    if res.rc and m:
        res.missing, res.uv_needed = "uv", m.group(1)
        return res
    m = RX_RUSTUP_MISSING.search(res.output) if res.rc else None
    if m:
        res.missing = m.group(1) or (f"cargo {m.group(2)}" if m.group(2) else f"the Rust toolchain {m.group(3)}")
        return res
    res.missing = gradle_missing(res.output, cmd) if res.rc else None
    if res.missing:
        return res
    res.diags, ignored = parse(res.output + lint_reports(res.output, cwd))
    if "gofmt" in cmd:
        res.diags += gofmt_diags(res.output, "error" if res.rc else "warning")
    kept = [d for d in res.diags if not _vendored(d[1])]
    if res.diags and not kept:
        ignored = True  # every finding was in node_modules/.venv: not the project's code
    res.diags = kept
    if res.rc and not res.diags:
        res.missing = missing_tool(res.rc, res.output, cmd)
        if not res.missing:
            if ignored:
                res.ignored_only = True
            elif custom:
                res.diags = [("error", failure_summary(res.output, cmd, res.rc))]
            else:
                res.diags = [("error", ln) for ln in raw_lines(res.output)] or \
                    [("error", f"`{cmd}` exited {res.rc}")]
    return res


# Lines a task runner prints around a failure that are not findings (B3).
RX_RUNNER_NOISE = re.compile(
    r"^(?:make(?:\[\d+\])?: (?:\*\*\* |(?:Entering|Leaving) directory)"
    r"|exit status \d+$"
    r"|FAIL\b"
    r"|npm (?:ERR!|error)"
    r"|> "
    r"|ELIFECYCLE\b|ERR_PNPM_\w+"
    r"|error Command failed with exit code \d+"
    r"|info Visit https?://"
    r"|task: Failed to run task"
    r"|FAILURE: Build failed|BUILD FAILED\b|\* (?:What went wrong|Try|Get more help|Exception is):"
    r"|\d+ actionable tasks?:|Run with --(?:stacktrace|info|debug|scan)"
    r"|# [\w./\[\]@-]+$)")
RX_BARE_FILE = re.compile(r"^(?:\./)?[\w@.+-][\w@./+-]*\.[A-Za-z0-9]+$")


def failure_summary(output: str, cmd: str, rc: int | None) -> str:
    """One line for a failed custom-part command with no parsed diagnostics:
    the first meaningful line, with runner noise (make/npm/pnpm/yarn/task
    chatter, `exit status N`, `FAIL`, `> script` echoes) and bare file names
    left out. Only bare names left (e.g. `gofmt -l` behind `make lint`) ->
    "`cmd` exited N: listed a.go, b.go"; nothing left -> "`cmd` exited N"."""
    files: list[str] = []
    for ln in raw_lines(output):
        if RX_RUNNER_NOISE.match(ln):
            continue
        if RX_BARE_FILE.match(ln):
            if ln not in files:
                files.append(ln)
            continue
        return ln
    head = f"`{cmd}` exited {rc}"
    if files:
        more = f" (+{len(files) - 3} more)" if len(files) > 3 else ""
        return f"{head}: listed {', '.join(files[:3])}{more}"
    return head


def _vendored(text: str) -> bool:
    """True when a diagnostic points into node_modules/.venv/.git (scanners that
    ignore .gitignore outside a git repo, e.g. ast-grep, report those)."""
    path = text.split(" ", 1)[0].split(":", 1)[0]
    return any(seg in SKIP_DIRS - {".cook"} for seg in path.split("/"))


def gofmt_diags(output: str, sev: str) -> list[tuple[str, str]]:
    """`gofmt -l` lists bare file names and `gofmt -d` prints `diff x.go.orig
    x.go` headers: turn each into one "not formatted" finding (parse() would
    read a bare name as an ESLint file header and drop it)."""
    out: list[tuple[str, str]] = []
    for ln in output.splitlines():
        s = ln.strip()
        m = RX_GOFMT_DIFF.match(s)
        name = m.group(1) if m else (s if RX_GO_FILE.match(s) else None)
        if name:
            item = (sev, f"{name}: not formatted (run `gofmt -w {name}`)")
            if item not in out:
                out.append(item)
    return out


RX_UV_OLD = re.compile(r"Required uv version `?([^`\s]+)`? does not match")


def uv_note(spec: str) -> str:
    m = re.match(r"^\s*(>=|>|==|~=|<=|<)?\s*(.+)$", spec)
    want = f"{m.group(1) or '>='} {m.group(2)}" if m else spec
    return f"cook: this project needs uv {want}; run `uv self update`."


RX_NO_JAVA = re.compile(r"Unable to locate a Java Runtime|(?m:^ERROR: JAVA_HOME is )")
RX_NO_LIBS = re.compile(r"Could not resolve all (?:files|artifacts|dependencies)|No cached version of |Could not GET '"
                        r"|was not found in any of the following sources")


def gradle_missing(out: str, cmd: str) -> str | None:
    """What a Gradle or ktlint run lacked to check anything (v1.25.0). Not when the output
    holds a finding: then some of the code was checked."""
    if not re.search(r"\bgradlew?\b|\bktlint\b", cmd):
        return None
    if RX_NO_JAVA.search(out):
        return "Java"
    m = re.search(r"(?:Cannot find a Java installation|No matching toolchains?)[^\n]*languageVersion=(\d+)", out)
    if m:
        return f"Java {m.group(1)}"
    if 'Exception in thread "main"' in out and cmd.startswith("ktlint"):
        return "a ktlint that works"
    if "SDK location not found" in out:
        return "the Android SDK"
    if RX_NO_LIBS.search(out) and not parse(out)[0]:
        return "a library this build needs"
    return None


RX_LINT_REPORT = re.compile(r"full lint text report is located at:\s*\n\s*(\S.*\.txt)\s*$", re.M)


def lint_reports(out: str, cwd: Path) -> str:
    """Android Lint prints only its first problem; the rest is in a text file per module."""
    text = ""
    for rel in RX_LINT_REPORT.findall(out)[:20]:
        try:
            body = (cwd / rel).read_text(encoding="utf-8", errors="replace")[:400_000]
        except OSError:
            continue
        for prefix in {str(cwd), os.path.realpath(cwd)}:
            body = body.replace(prefix.rstrip("/") + "/", "")
        text += "\n" + body
    return text


RX_RUSTUP_MISSING = re.compile(r"error: '([\w-]+)' is not installed for the toolchain|error: no such command: `(clippy|fmt|deny)`"
                              r"|error: toolchain '([^']+)' is not installed")

MISSING = [
    re.compile(r"(?:^|\s)(?:sh: )?(?:line \d+: )?([\w@./-]+): (?:command )?not found", re.M),
    re.compile(r"Failed to spawn: `([^`]+)`"),
    re.compile(r"No such file or directory.*?`?([\w.-]+)`?$", re.M),
]


def missing_tool(rc: int, out: str, cmd: str) -> str | None:
    if rc == 127 or "command not found" in out or "Failed to spawn" in out:
        for rx in MISSING:
            m = rx.search(out)
            if m:
                return m.group(1)
        words = [w for w in shlex.split(cmd) if w not in ("uv", "run", "npx", "pnpm", "exec")] if cmd else []
        return words[0] if words else "tool"
    return None


RX_ESLINT_ITEM = re.compile(r"^\s+(\d+):(\d+)\s+(error|warning)\s+(.+?)(?:\s{2,}([@\w/-]+))?\s*$")
RX_TSC = re.compile(r"^(.+?)\((\d+),(\d+)\): (error|warning) (TS\d+): (.*)$")
RX_TSC_PRETTY = re.compile(r"^(.+?):(\d+):(\d+) - (error|warning) (TS\d+): (.*)$")
RX_UNIX = re.compile(r"^(\S[^:\s]*):(\d+):(\d+):\s*(?:(error|warning|warn|info|hint)\b[:\[]?)?\s*(.+)$")
RX_RUST = re.compile(r"^(error|warning|warn|info|hint|help|note)(?:\[([^\]]+)\])?:\s*(.+)$")
RX_RUFF = re.compile(r"^([A-Z]{1,4}\d{2,4})(?: \[\*\])? (.+)$")
RX_NAMED = re.compile(r"^([a-z][\w-]*): (.+)$")  # ruff format: "unformatted: File would be reformatted"
RX_LOC = re.compile(r"^\s*(?:-->|┌─|╭─|╭─\[|-->)\s*([^\s\]]+?)\]?\s*$")
RX_REFORMAT = re.compile(r"^Would reformat: (.+)$")
RX_ESLINT_HEADER = re.compile(r"^(?:(?:/|[A-Za-z]:[\\/])[^:]*|[^\s:]+)\.\w+\s*$")
RX_IGNORED = re.compile(r"File ignored because|File ignored by default")
RX_CARGO_SUMMARY = re.compile(r"^(?:could not compile |aborting due to |build failed|\d+ warnings? emitted"
                              r"|`[^`]+` \(.*\) generated \d+ warnings?)")
RX_GO_FILE = re.compile(r"^(?:\./)?[^\s:]+\.go$")
RX_GOFMT_DIFF = re.compile(r"^diff (?:-u )?(?:\S+\.orig) (\S+\.go)$")
# v1.9.0 mobile tools. Formats checked against real output on macOS (dart 3.14,
# swift 6.3, swift-format, SwiftLint 0.65); Kotlin 2.5, Android Lint 9.5, detekt 1.23
# and 2.0 alpha, ktlint 2.0 from real output (v1.25.0); flutter from its documented format.
RX_DART = re.compile(r"^\s*(error|warning|info) - (\S+?):(\d+):(\d+) - (.+?)(?: - ([a-z][a-z0-9_]*))?\s*$")
RX_FLUTTER = re.compile(r"^\s*(error|warning|info) [•-] (.+?) [•-] (\S+?):(\d+):(\d+) [•-] ([a-z][a-z0-9_]*)\s*$")
RX_DART_FMT = re.compile(r"^Changed (\S.*\.dart)$")
RX_ANDROID_LINT = re.compile(r"^(\S[^:]*?):(\d+): (Error|Warning|Information|Hint): (.+?)(?: \[([\w-]+)\])?\s*$")
RX_KOTLIN = re.compile(r"^(e|w|i): (?:file://)?(\S+?):(\d+):(\d+):? (.+)$")
RX_KOTLIN_OLD = re.compile(r"^(e|w|i): (\S+?): \((\d+), (\d+)\): (.+)$")
RX_SWIFT_DRIVER = re.compile(r"^error: [\w-]+ command failed with exit code \d+")
SEV = {"error": "error", "warning": "warning", "warn": "warning", "info": "warning", "hint": "warning",
       "information": "warning", "e": "error", "w": "warning", "i": "warning"}


def _loc_after(lines: list[str], i: int) -> str | None:
    for j in range(i + 1, min(i + 4, len(lines))):
        m = RX_LOC.match(lines[j])
        if m:
            return m.group(1)
    return None


def _parse_mobile(ln: str) -> tuple[str, str] | None:
    """dart / flutter analyze, dart format, Android lint, Kotlin compiler lines
    and swift build's driver tally. Returns a diagnostic, ("", "") for a line
    to drop, or None when the line is not one of these."""
    m = RX_DART.match(ln)
    if m:
        sev = SEV[m.group(1)]
        rule = f" ({m.group(6)})" if m.group(6) else ""
        return sev, f"{m.group(2)}:{m.group(3)}:{m.group(4)} {sev} {m.group(5)}{rule}"
    m = RX_FLUTTER.match(ln)
    if m:
        sev = SEV[m.group(1)]
        return sev, f"{m.group(3)}:{m.group(4)}:{m.group(5)} {sev} {m.group(2)} ({m.group(6)})"
    m = RX_DART_FMT.match(ln)
    if m:
        return "error", f"{m.group(1)}: not formatted (run the formatter)"
    m = RX_ANDROID_LINT.match(ln)
    if m:
        sev = SEV[m.group(3).lower()]
        rule = f" ({m.group(5)})" if m.group(5) else ""
        return sev, f"{m.group(1)}:{m.group(2)} {sev} {m.group(4)}{rule}"
    m = RX_KOTLIN.match(ln) or RX_KOTLIN_OLD.match(ln)
    if m:
        sev = SEV[m.group(1)]
        return sev, f"{m.group(2)}:{m.group(3)}:{m.group(4)} {sev} {m.group(5)}"
    if RX_SWIFT_DRIVER.match(ln):
        return "", ""  # "error: emit-module command failed …": the real errors follow
    return None


def parse(output: str) -> tuple[list[tuple[str, str]], bool]:
    """Pull (severity, one-line text) diagnostics out of ESLint stylish, tsc,
    ruff (full/concise/format), ast-grep, ty, go, cargo, and (v1.9.0) dart /
    flutter analyze, dart format, swift build, SwiftLint, swift-format,
    Android lint and Kotlin output. Returns (diags,
    saw_eslint_ignored_notice). ESLint's "File ignored" warning is dropped."""
    lines = output.splitlines()
    diags: list[tuple[str, str]] = []
    header = ""
    ignored = False
    for i, ln in enumerate(lines):
        if not ln.strip():
            continue
        if RX_IGNORED.search(ln):
            ignored = True
            continue
        m = RX_ESLINT_ITEM.match(ln)
        if m and header:
            rule = f" ({m.group(5)})" if m.group(5) else ""
            diags.append((m.group(3), f"{header}:{m.group(1)}:{m.group(2)} {m.group(3)} {m.group(4)}{rule}"))
            continue
        m = RX_TSC.match(ln) or RX_TSC_PRETTY.match(ln)
        if m:
            diags.append((m.group(4), f"{m.group(1)}:{m.group(2)}:{m.group(3)} {m.group(4)} {m.group(5)}: {m.group(6)}"))
            continue
        mobile = _parse_mobile(ln)
        if mobile:
            if mobile[0]:
                diags.append(mobile)
            continue
        m = RX_REFORMAT.match(ln)
        if m:
            diags.append(("error", f"{m.group(1)}: not formatted (run the formatter)"))
            continue
        m = RX_RUST.match(ln)
        if m:
            sev = SEV.get(m.group(1))
            if sev:
                loc = _loc_after(lines, i)
                if not loc and not m.group(2) and RX_CARGO_SUMMARY.match(m.group(3)):
                    continue  # cargo's "could not compile …" / "generated N warnings" tally

                rule = f" ({m.group(2)})" if m.group(2) else ""
                diags.append((sev, f"{loc + ' ' if loc else ''}{sev} {m.group(3)}{rule}"))
            continue
        m = RX_RUFF.match(ln) or RX_NAMED.match(ln)
        if m and _loc_after(lines, i):
            diags.append(("error", f"{_loc_after(lines, i)} error {m.group(1)} {m.group(2)}"))
            continue
        m = RX_UNIX.match(ln[5:] if ln.startswith("vet: ") else ln)  # go vet type errors
        if m and not ln.startswith(" "):
            sev = SEV.get(m.group(4) or "error", "error")
            diags.append((sev, f"{m.group(1)}:{m.group(2)}:{m.group(3)} {sev} {m.group(5)}"))
            continue
        if RX_ESLINT_HEADER.match(ln):
            header = ln.strip()  # ESLint stylish file header for the items that follow
    seen: set[str] = set()
    out = []
    for sev, text in diags:
        if text not in seen:
            seen.add(text)
            out.append((sev, text))
    return out, ignored


RX_KEY_LOC = re.compile(r"^(.+?):(\d+)(?::(\d+))?$")
RX_KEY_TRAIL = re.compile(r"\(([@\w./-]+)\)$")
RX_KEY_CODE = re.compile(r"^(?:[A-Z]{1,4}\d{2,4}|TS\d+:?)$")


def diag_key(text: str) -> tuple | None:
    """(file, line, col, rule) for a formatted diagnostic, or None when the
    location or rule id cannot be read (such lines are never de-duplicated)."""
    words = text.split(" ")
    if len(words) < 3:
        return None
    m = RX_KEY_LOC.match(words[0])
    if not m or words[1] not in ("error", "warning"):
        return None
    t = RX_KEY_TRAIL.search(text)
    if t:
        rule = t.group(1)
    elif RX_KEY_CODE.match(words[2]):
        rule = words[2].rstrip(":")
    else:
        return None
    return (m.group(1), m.group(2), m.group(3), rule)


def dedupe(lint: Result | None, floor: Result | None) -> None:
    """Drop from `lint` any finding the floor also reported (same file, line,
    column and rule id); the floor's copy is kept. If that empties a failed
    lint result, it no longer counts as a failure."""
    if not lint or not floor or not lint.diags or not floor.diags:
        return
    seen = {k for k in (diag_key(t) for _, t in floor.diags) if k}
    kept = [d for d in lint.diags if diag_key(d[1]) not in seen]
    if len(kept) != len(lint.diags):
        lint.diags = kept
        if not kept:
            lint.all_dupes = True


def raw_lines(output: str) -> list[str]:
    """Fallback when nothing parsed: meaningful lines, code frames dropped."""
    keep = []
    for ln in output.splitlines():
        s = ln.strip()
        if not s or re.match(r"^(\d+\s*)?[|│┆]", s) or set(s) <= set("^~-=─ "):
            continue
        keep.append(s)
    return keep


def clip(s: str) -> str:
    return s if len(s) <= MAX_LINE else s[:MAX_LINE - 1] + "…"


def format_diags(diags: list[tuple[str, str]], limit: int = MAX_DIAGS) -> list[str]:
    lines = [clip(t) for _, t in diags[:limit]]
    if len(diags) > limit:
        lines.append(f"…and {len(diags) - limit} more")
    return lines


def counts(n_err: int, n_warn: int) -> str:
    parts = []
    if n_err:
        parts.append(f"{n_err} error{'s' if n_err != 1 else ''}")
    if n_warn:
        parts.append(f"{n_warn} warning{'s' if n_warn != 1 else ''}")
    return ", ".join(parts) or "failed"


# --------------------------------------------------------------------- modes

def emit(obj: dict) -> None:
    sys.stdout.write(json.dumps(obj, ensure_ascii=False))
    sys.stdout.flush()


def deny_reason(rel: str, part: dict, cook_owned: bool) -> str:
    if cook_owned:
        return (f"`{rel}` is cook-owned (base config / security floor). Do not edit it. "
                "To change the stack run `python3 ~/.claude/skills/cook/scripts/cook_stack.py update`, "
                "or ask the user.")
    pm = str(part.get("packageManager") or "")
    name = rel.rsplit("/", 1)[-1]
    if pm == "uv" or name in ("pyproject.toml", "uv.lock"):
        hint = "For dependencies use `uv add` / `uv remove` via Bash."
    elif pm in ("npm", "pnpm", "yarn", "bun"):
        add = {"npm": "npm i -D", "pnpm": "pnpm add -D", "yarn": "yarn add -D", "bun": "bun add -d"}[pm]
        hint = f"For dependencies use `{add} <pkg>` via Bash."
    elif name == "go.mod":
        hint = "For dependencies use `go get <module>` / `go mod tidy` via Bash."
    elif name in ("Cargo.toml", "Cargo.lock"):
        hint = "For dependencies use `cargo add` / `cargo remove` / `cargo update <name>` via Bash."
    elif name == "gradle.lockfile":
        hint = "After a dependency change run `./gradlew dependencies --write-locks` via Bash."
    elif rel.startswith("gradle/wrapper/") or name in ("gradlew", "gradlew.bat"):
        hint = "To change the Gradle version run `./gradlew wrapper --gradle-version <version>` via Bash."
    elif "baseline" in name and pm == "gradle":
        hint = "A baseline hides every problem that exists now."
    else:
        hint = ""
    if is_custom(part):
        owner = f"custom cook stack for `{part.get('root') or '.'}`"
    else:
        owner = f"cook stack `{part.get('stack', '?')}`"
    return (f"`{rel}` is a protected tool config ({owner}). "
            f"Fix the code instead of loosening lint/type/test settings. {hint} "
            "If the config really must change, ask the user.").replace("  ", " ").strip()


def _lint_tables(text: str) -> str:
    """The lint tables of a Cargo.toml, without comments, spacing or order. Read as text:
    an edit in progress may not be valid TOML."""
    out, table = [], None
    for ln in text.splitlines():
        ln = re.sub(r"\s+", "", re.sub(r"(^|\s)#.*$", "", ln)).replace("'", '"')
        if ln.startswith("["):
            table = ln.strip("[]").replace('"', "")
            if table == "lints" or re.match(r"(?:workspace\.)?lints(?:\.|$)", table):
                out.append(f"[{table}]")
            else:
                table = None
        elif ln and (table or re.match(r"(?:workspace\.)?lints[.=]", ln)):
            out.append(f"{table}:{ln}")
    return "\n".join(sorted(out))


def cargo_lints_changed(data: dict, file: Path) -> bool:
    """v1.24.0: would this edit change lint levels that Cargo.toml already has? Everything
    else in the file is the agent's to edit."""
    if file.name != "Cargo.toml" or not file.is_file():
        return False
    before = file.read_text(encoding="utf-8", errors="replace")
    old = _lint_tables(before)
    if not old:
        return False
    inp = data.get("tool_input") if isinstance(data.get("tool_input"), dict) else {}
    if isinstance(inp.get("content"), str):
        return _lint_tables(inp["content"]) != old
    after = before
    for e in inp["edits"] if isinstance(inp.get("edits"), list) else [inp]:
        if isinstance(e, dict) and isinstance(e.get("old_string"), str) and isinstance(e.get("new_string"), str):
            after = after.replace(e["old_string"], e["new_string"], -1 if e.get("replace_all") else 1)
    return _lint_tables(after) != old


def _in_part_cook_dir(root: Path, lock: dict, file: Path) -> bool:
    """True when `file` is under `<part root>/.cook/` for any part (cook parts
    keep their layer bases and floor in `<part>/.cook/<stack>/`)."""
    for part in lock["parts"]:
        if not isinstance(part, dict):
            continue
        try:
            rel = file.relative_to(part_root(root, part)).as_posix()
        except ValueError:
            continue
        if glob_match(IMPLICIT_PROTECTED, rel):
            return True
    return False


def _shell():
    """The shell add-on (cook_shell.py), or None when it is not installed."""
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    try:
        import cook_shell  # noqa: PLC0415
    except ImportError:
        return None
    return cook_shell


def mode_shell_post(data: dict, file: Path) -> bool:
    """After-edit checks for a shell script, where `cook_shell.py on` was run.
    True when the file was handled here."""
    shell = _shell()
    res = shell.post_edit(data, file, tool_env) if shell else None
    if res is None:
        return False
    root, rel = res["root"], res["rel"]
    session = str(data.get("session_id") or "")
    diags = [("error", f"{rel}: {t}") for t in hidden_checks(data, file, {"floorFile": "ast-grep"})] + res["problems"]
    notes = [t for k, t in res["notes"] if note_once(root, session, k)]
    errs = sum(1 for s, _ in diags if s == "error")
    if not diags and not notes:
        return True
    body = []
    if diags:
        body = [f"cook: {rel} — {counts(errs, len(diags) - errs)}"] + format_diags(sorted(diags, key=lambda d: d[0] != "error"))
    text = "\n".join(body + notes)
    emit({"decision": "block", "reason": text} if errs else
         {"hookSpecificOutput": {"hookEventName": "PostToolUse", "additionalContext": text}})
    return True


def mode_pre(data: dict) -> int:
    proj = project_of(data)
    file = target_path(data)
    shell = _shell() if file else None
    why = shell.deny(data, file) if shell else None
    if why:
        emit({"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "deny",
                                     "permissionDecisionReason": why}})
        return 0
    if not proj or not file:
        return 0
    root, lock = proj
    try:
        rel_root = file.relative_to(root).as_posix()
    except ValueError:
        return 0
    if glob_match(IMPLICIT_PROTECTED, rel_root) or _in_part_cook_dir(root, lock, file):
        emit({"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "deny",
                                     "permissionDecisionReason": deny_reason(rel_root, {}, True)}})
        return 0
    hit = route(root, lock, file)
    if not hit:
        return 0
    part, rel = hit
    pats = guarded_patterns(part)
    if any(glob_match(p, rel) for p in pats) and not own_config_released(part, rel):
        emit({"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "deny",
                                     "permissionDecisionReason": deny_reason(rel, part, False)}})
    elif part.get("stack") == "rust" and not {"hook.pre", "guard.configs", "lint"} & part_off(part) \
            and cargo_lints_changed(data, file):
        emit({"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "deny",
                                     "permissionDecisionReason": (
                                         f"This edit changes the lint levels in `{rel}`. Fix the code instead of loosening "
                                         "a lint; the rest of the file is yours to edit. If a level really must change, "
                                         "ask the user.")}})
    return 0


def _wanted(rel: str, part: dict) -> bool:
    if any(seg in SKIP_DIRS for seg in rel.split("/")[:-1]):
        return False
    globs = [g for g in part.get("fileGlobs") or [] if isinstance(g, str)]
    return any(glob_match(g, rel) for g in globs)


def _note(res: Result, timeout: int) -> str:
    if res.timed_out:
        return f"cook: `{res.name}` timed out after {timeout}s; skipped."
    return f"cook: `{res.missing}` is not installed here, so `{res.name}` was skipped. Install the project's dev dependencies."


def _mark_dirty(root: Path, part: dict) -> None:
    st = load_state(root)
    dirty = set(st.get("dirty", []))
    key = str(part.get("root") or ".")
    if key not in dirty:
        st["dirty"] = sorted(dirty | {key})
        save_state(root, st)


def relocate(diags: list[tuple[str, str]], rel: str) -> list[tuple[str, str]]:
    """Some per-file checkers name the file relative to its own folder
    (`dart analyze lib/a.dart` prints `a.dart:3:11`). Put the part-relative
    path back so the agent can find it."""
    diags = [(s, rel + t[len("<stdin>"):] if t.startswith("<stdin>:") else t) for s, t in diags]
    base = rel.rsplit("/", 1)[-1]
    if base == rel:
        return diags
    return [(s, rel + t[len(base):] if t.startswith(base + ":") else t) for s, t in diags]


RX_FLOOR_IGNORE = re.compile(r"ast-grep-ignore")
RX_RUST_ALLOW = re.compile(r"#(!?)\[\s*(allow|expect)\s*\(((?:[^()\[\]\"]|\"(?:[^\"\\]|\\.)*\")*)\)\s*\]")
RX_GO_GENERATED = re.compile(r"(?m)^// Code generated .* DO NOT EDIT\.\s*$")


def _edit_texts(data: dict, file: Path) -> tuple[str, str]:
    """(before, after) of what this edit touched. A Write has no `before` in its
    input: use the original the tool reports, else the committed file."""
    inp = data.get("tool_input") if isinstance(data.get("tool_input"), dict) else {}
    edits = inp.get("edits") if isinstance(inp.get("edits"), list) else [inp]
    edits = [e for e in edits if isinstance(e, dict) and isinstance(e.get("new_string"), str)]
    if edits:
        return ("\n".join(str(e.get("old_string") or "") for e in edits),
                "\n".join(e["new_string"] for e in edits))
    if not isinstance(inp.get("content"), str):
        return "", ""
    resp = data.get("tool_response")
    before = resp.get("originalFile") if isinstance(resp, dict) else None
    if not isinstance(before, str):
        r = _git(file.parent, "show", f"HEAD:./{file.name}")
        before = r.stdout if r and r.returncode == 0 else ""
    return before, inp["content"]


def hidden_checks(data: dict, file: Path, cmds: dict) -> list[str]:
    """Comments this edit added that hide code from the checks without a trace.
    A floor rule can't report them: the comment hides that rule too. Only new
    ones count, so an old comment is never raised again."""
    before, after = _edit_texts(data, file)

    def added(rx: re.Pattern) -> bool:
        return len(rx.findall(after)) > len(rx.findall(before))

    out = []
    if cmds.get("floorFile") and added(RX_FLOOR_IGNORE):
        out.append("this edit added `ast-grep-ignore`, which hides code from cook's security floor. Remove it and "
                   "fix the code. If the finding is wrong, tell the user: only they can switch a floor rule off.")
    if file.suffix == ".go" and cmds.get("lintFile") and added(RX_GO_GENERATED):
        out.append("this edit added a `// Code generated ... DO NOT EDIT.` line, so golangci-lint skips the whole "
                   "file. Remove it unless a generator wrote this file.")
    if file.suffix == ".rs" and cmds.get("lint"):
        def attrs(text: str, keep) -> int:
            return sum(1 for m in RX_RUST_ALLOW.finditer(text) if keep(m))

        def new(keep) -> bool:
            return attrs(after, keep) > attrs(before, keep)

        if new(lambda m: m.group(1) and m.group(2) == "allow"):
            out.append("this edit added a file-wide `#![allow(...)]`, which switches a lint off for everything below it. "
                       "Fix the code, or put `#[expect(<lint>, reason = \"...\")]` on the one item that needs it.")
        if new(lambda m: not m.group(1) and not re.search(r"\breason\s*=", m.group(3))):
            out.append("this edit silenced a lint without a reason. Fix the code, or say why it is right: "
                       "`#[expect(<lint>, reason = \"...\")]`.")
    if file.suffix in (".kt", ".kts") and cmds.get("floorFile"):
        out += kotlin_hidden(before, after, file)
    return out


RX_KT_FILE_SUPPRESS = re.compile(r"@file:\s*(?:\[[^\]]*)?Suppress(?:Lint)?\b")
RX_KT_SUPPRESS = re.compile(r"@(?:field:|get:|set:|param:)?Suppress(?:Lint)?\s*\(")
RX_GRADLE_LOOSE = re.compile(r"\babortOnError\s*=\s*false|\bcheckReleaseBuilds\s*=\s*false|\b(?:isI|i)gnoreFailures\s*=\s*true"
                             r"|\ballWarningsAsErrors\s*=\s*false|\bignoreWarnings\s*=\s*true|\bdisable\s*(?:\+=|\.add)"
                             r"|-Xwarning-level=\S+:disabled")


def _bare_suppress(text: str) -> int:
    """@Suppress annotations with no comment beside or just above them."""
    lines = text.splitlines()
    return sum(1 for i, ln in enumerate(lines) if RX_KT_SUPPRESS.search(ln) and "//" not in ln and "*/" not in ln
               and not (i and lines[i - 1].strip().startswith(("//", "*", "/*"))))


def kotlin_hidden(before: str, after: str, file: Path) -> list[str]:
    out = []
    count = lambda rx: len(rx.findall(after)) - len(rx.findall(before))  # noqa: E731
    if count(RX_KT_FILE_SUPPRESS) > 0:
        out.append("this edit added `@file:Suppress`, which switches a check off for the whole file. Fix the code, or put "
                   "`@Suppress` on the one item that needs it, with a comment that says why.")
    elif _bare_suppress(after) > _bare_suppress(before):
        out.append("this edit silenced a check without a reason. Fix the code, or add a comment that says why it is right.")
    if file.name.endswith(".gradle.kts") and count(RX_GRADLE_LOOSE) > 0:
        out.append("this edit makes the build ignore problems (such as `abortOnError = false` or a disabled check). Undo it "
                   "and fix the code. If it really must change, ask the user.")
    return out


RX_GRADLE_RUN = re.compile(r"(\./gradlew|gradle)((?: [\w:-]+)+)")


def join_gradle(jobs: list[tuple]) -> list[tuple]:
    """Two Gradle runs in one project wait for each other, so a part's checks become one run."""
    out: list[tuple] = []
    for job in jobs:
        part, name, cmd, proot, env = job
        m = RX_GRADLE_RUN.fullmatch(cmd.strip())
        i = next((i for i, o in enumerate(out) if m and o[0] is part and RX_GRADLE_RUN.fullmatch(o[2].strip())
                  and o[2].split()[0] == m.group(1)), None)
        if i is None:
            out.append(job)
            continue
        words = list(dict.fromkeys(out[i][2].split() + m.group(2).split()))
        tasks = [w for w in words[1:] if not w.startswith("--")]
        flags = [w for w in dict.fromkeys([*words, "--continue"]) if w.startswith("--")]
        out[i] = (part, f"{out[i][1]} + {name}", " ".join([words[0], *tasks, *flags]), proot, env)
    return out


def file_edition(file: Path, proot: Path) -> str:
    """The Rust edition of the crate a file belongs to: rustfmt formats by edition and,
    given one file, never reads Cargo.toml."""
    from cook_detect import _rust_edition  # noqa: PLC0415
    for d in file.parents:
        if (d / "Cargo.toml").is_file():
            return _rust_edition(d)
        if d == proot:
            break
    return _rust_edition(proot)


RX_GO_BUILD_LINE = re.compile(r"(?m)^//go:build\s+\S")
RX_GO_OS_ARCH = re.compile(r"_(?:aix|android|darwin|dragonfly|freebsd|illumos|ios|js|linux|netbsd|openbsd|plan9|"
                           r"solaris|wasip1|windows|386|amd64|arm|arm64|loong64|mips\w*|ppc64\w*|riscv64|s390x|wasm)"
                           r"(?:_test)?\.go$")


def go_skipped(file: Path, rel: str, proot: Path, env: dict) -> str | None:
    """A Go file that this build leaves out (a `//go:build` tag, or a name such as
    `x_windows.go`): go vet, golangci-lint and go test pass without reading it."""
    if file.suffix != ".go":
        return None
    try:
        head = file.read_text(encoding="utf-8", errors="replace")[:4000]
    except OSError:
        return None
    if not (RX_GO_BUILD_LINE.search(head) or RX_GO_OS_ARCH.search(file.name)):
        return None
    for name in (".golangci.yml", ".golangci.yaml", ".golangci.toml", ".golangci.json"):
        try:
            if "build-tags" in (proot / name).read_text(encoding="utf-8", errors="replace"):
                return None   # the project chose its own tags; go list would not know them
        except OSError:
            pass
    try:
        r = subprocess.run(["go", "list", "-e", "-f", '{{join .IgnoredGoFiles "\\n"}}', "."], cwd=str(file.parent),
                           env=env, capture_output=True, text=True, timeout=10, stdin=subprocess.DEVNULL)
    except (OSError, subprocess.SubprocessError):
        return None
    if file.name not in r.stdout.split("\n"):
        return None
    return (f"cook: {rel} was not checked by go vet, golangci-lint or go test: its build tag or file name leaves it "
            "out of this build. Check it with `go vet -tags <tag>` or `GOOS=<system> go vet`, and tell the user what "
            "was not checked.")


def mode_post(data: dict) -> int:
    proj = project_of(data)
    file = target_path(data)
    if file and file.is_file() and mode_shell_post(data, file):
        return 0
    if not proj or not file or not file.is_file():
        return 0
    root, lock = proj
    hit = route(root, lock, file)
    if not hit:
        return 0
    part, rel = hit
    if not _wanted(rel, part):
        return 0
    off = part_off(part)
    if "hook.post" in off:
        if "hook.stop" not in off:
            _mark_dirty(root, part)
        return 0
    session = str(data.get("session_id") or "")
    if not custom_allowed(root, lock, part, session):
        if note_once(root, session, "wrong-repo"):
            emit({"hookSpecificOutput": {"hookEventName": "PostToolUse", "additionalContext": WRONG_REPO_NOTE}})
        return 0
    proot = part_root(root, part)
    if "hook.stop" not in off:
        _mark_dirty(root, part)
    cmds = part.get("commands") or {}
    env = tool_env(root, proot)
    problems: list[str] = []
    notes: list[str] = []
    diags: list[tuple[str, str]] = []
    warn_only_ctx: list[tuple[str, str]] = []
    ran: dict[str, Result] = {}
    for text in hidden_checks(data, file, cmds):
        if not problems:
            problems.append("a check was hidden")
        diags.append(("error", f"{rel}: {text}"))
    for name in ("lintFile", "floorFile"):
        tpl = cmds.get(name)
        if not isinstance(tpl, str) or not tpl.strip():
            continue
        if "{edition}" in tpl:
            tpl = tpl.replace("{edition}", file_edition(file, proot))
        cmd = tpl.replace("{file}", shlex.quote(rel))
        ran[name] = run_command(name, cmd, proot, env, POST_TIMEOUT, noisy(part, name))
        ran[name].diags = relocate(ran[name].diags, rel)
    dedupe(ran.get("lintFile"), ran.get("floorFile"))
    if "lintFile" in ran and not ran["lintFile"].missing:
        skipped = go_skipped(file, rel, proot, env)
        if skipped and note_once(root, session, f"go-skipped:{rel}"):
            notes.append(skipped)
    for name, res in ran.items():
        if res.uv_needed:
            if note_once(root, session, "uv-old"):
                notes.append(uv_note(res.uv_needed))
            continue
        if res.missing or res.timed_out:
            if note_once(root, session, f"{name}:{res.missing or 'timeout'}"):
                notes.append(_note(res, POST_TIMEOUT))
            continue
        if res.failed:
            problems.append(f"{name} {counts(res.errors, res.warnings)}")
            diags.extend(res.diags)
        elif res.diags:
            warn_only_ctx.extend(res.diags)
    if problems:
        allp = sorted(diags + warn_only_ctx, key=lambda d: d[0] != "error")
        body = [f"cook: {rel} — " + "; ".join(problems)] + format_diags(allp) + notes
        emit({"decision": "block", "reason": "\n".join(body)})
    elif warn_only_ctx or notes:
        body = ([f"cook: {rel} — {counts(0, len(warn_only_ctx))}"] + format_diags(warn_only_ctx)
                if warn_only_ctx else []) + notes
        emit({"hookSpecificOutput": {"hookEventName": "PostToolUse", "additionalContext": "\n".join(body)}})
    return 0


def mode_stop(data: dict) -> int:
    if data.get("stop_hook_active") is True:
        return 0
    proj = project_of(data)
    if not proj:
        return 0
    root, lock = proj
    st = load_state(root)
    dirty = set(st.get("dirty", []))
    force = os.environ.get("COOK_HOOK_STOP_ALWAYS") == "1"
    parts = [p for p in lock["parts"] if isinstance(p, dict)
             and (force or str(p.get("root") or ".") in dirty)]
    if not parts:
        return 0
    st["dirty"] = sorted(dirty - {str(p.get("root") or ".") for p in parts})
    save_state(root, st)
    parts = [p for p in parts if "hook.stop" not in part_off(p)]
    if not parts:
        return 0
    session = str(data.get("session_id") or "")
    wrong_repo = False
    if any(is_custom(p) for p in parts):
        kept = [p for p in parts if custom_allowed(root, lock, p, session)]
        wrong_repo = len(kept) != len(parts)
        parts = kept
    pre_note = [WRONG_REPO_NOTE] if wrong_repo and note_once(root, session, "wrong-repo") else []
    jobs = []
    for part in parts:
        proot = part_root(root, part)
        if not proot.is_dir():
            continue
        env = tool_env(root, proot)
        cmds = part.get("commands") or {}
        for name in STOP_COMMANDS:
            cmd = cmds.get(name)
            if (name == "typecheck" and str(cmd).startswith("cargo check")
                    and str(cmds.get("lint")).startswith("cargo clippy")):
                continue   # Clippy compiles the same code, and Cargo would run the two one after the other
            if isinstance(cmd, str) and cmd.strip():
                jobs.append((part, name, cmd, proot, env))
    jobs = join_gradle(jobs)
    if not jobs:
        if pre_note:
            emit({"systemMessage": pre_note[0]})
        return 0
    with ThreadPoolExecutor(max_workers=min(len(jobs), 4)) as ex:
        results = list(ex.map(lambda j: (j[0], run_command(j[1], j[2], j[3], j[4], STOP_TIMEOUT,
                                                           noisy(j[0], j[1]))), jobs))
    by_part: dict[int, dict[str, Result]] = {}
    for part, res in results:
        by_part.setdefault(id(part), {})[res.name] = res
    for rs in by_part.values():
        dedupe(rs.get("lint"), rs.get("floor"))
    uv_spec = next((r.uv_needed for _, r in results if r.uv_needed), None)
    multi = len(lock["parts"]) > 1 or any(str(p.get("root") or ".") != "." for p in parts)
    summary: list[str] = []
    diags: list[tuple[str, str]] = []
    n_err = n_warn = 0
    for part, res in results:
        label = f"{part.get('root')}:{res.name}" if multi else res.name
        if res.uv_needed:
            continue
        if res.missing or res.timed_out:
            summary.append(f"{label} skipped ({'timed out' if res.timed_out else res.missing + ' not installed'})")
            continue
        if res.failed or res.diags:
            e, w = res.errors, res.warnings
            if res.failed and not e and not w:
                e = 1
            n_err += e
            n_warn += w
            summary.append(f"{label} {counts(e, w)}")
            # errors first, then warnings
            diags.extend(sorted(res.diags, key=lambda d: d[0] != "error"))
    note = ([uv_note(uv_spec)] if uv_spec and note_once(root, session, "uv-old") else []) + pre_note
    if not summary:
        if note:
            emit({"systemMessage": "\n".join(note)})
        return 0
    head = "cook: " + "; ".join(summary)
    if n_err or n_warn:
        head += f" (total {counts(n_err, n_warn)})"
    emit({"systemMessage": "\n".join([head] + format_diags(diags) + note)})
    return 0


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="cook Claude Code hook runner")
    ap.add_argument("mode", choices=["pre-edit", "post-edit", "stop", "entries"])
    args = ap.parse_args(argv)
    if args.mode == "entries":
        print(json.dumps({"hooks": hook_entries()}, indent=2))
        return 0
    try:
        data = json.loads(sys.stdin.read() or "null")
    except (ValueError, OSError):
        return 0
    if not isinstance(data, dict):
        return 0
    try:
        return {"pre-edit": mode_pre, "post-edit": mode_post, "stop": mode_stop}[args.mode](data)
    except Exception as e:  # noqa: BLE001 — a hook must never break the session
        print(f"cook_hook: {type(e).__name__}: {e}", file=sys.stderr)
        return 0


if __name__ == "__main__":
    sys.exit(main())
