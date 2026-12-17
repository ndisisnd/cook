#!/usr/bin/env python3
"""cook Claude Code hook runner (v1.7.0 Phase 2).

Claude Code calls this script from the project hooks that `cook_stack.py setup`
writes into `.claude/settings.json`. It reads the hook JSON on stdin, finds the
project through `.cook/stack.lock.json` (walking up from `cwd`), and runs the
resolved commands recorded in the lock. Stdlib only. It never crashes a
session: malformed input, no lock, a missing tool or a timeout all end in
exit 0 with no output or one short note.

Usage
-----
  cook_hook.py pre-edit    PreToolUse on Edit|Write|MultiEdit|NotebookEdit.
                           Denies edits to `.cook/**` and the part's
                           `protectedFiles` (JSON permissionDecision "deny").
  cook_hook.py post-edit   PostToolUse on Edit|Write|MultiEdit. If the file
                           matches a part's `fileGlobs`, runs `lintFile` then
                           `floorFile` (60s each). Failures -> {"decision":
                           "block","reason":...}: the reason is shown to Claude
                           next to the tool result (the edit already happened).
  cook_hook.py stop        Stop. Warn only (D3), never blocks. Runs
                           `typecheck`, `lint`, `floor` per part that had an
                           edit since the last Stop (120s each, in parallel).
                           Problems -> {"systemMessage": ...}, shown to the
                           user. Errors and warnings are counted separately.
                           Skipped when `stop_hook_active`. No tests (D4).
  cook_hook.py entries     Print the settings.json `hooks` block (debugging).

Output to the agent is short: at most 10 diagnostics, then "…and N more".
`hook_entries()` is the single source of the hook command text; cook_stack.py
imports it. Every cook entry's command contains MARKER ("cook_hook.py").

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
    env.update({"NO_COLOR": "1", "FORCE_COLOR": "0", "CLICOLOR": "0", "TERM": "dumb"})
    return env


def run_command(name: str, cmd: str, cwd: Path, env: dict, timeout: int) -> Result:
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
    res.diags, ignored = parse(res.output)
    kept = [d for d in res.diags if not _vendored(d[1])]
    if res.diags and not kept:
        ignored = True  # every finding was in node_modules/.venv: not the project's code
    res.diags = kept
    if res.rc and not res.diags:
        res.missing = missing_tool(res.rc, res.output, cmd)
        if not res.missing:
            if ignored:
                res.ignored_only = True
            else:
                res.diags = [("error", ln) for ln in raw_lines(res.output)] or \
                    [("error", f"`{cmd}` exited {res.rc}")]
    return res


def _vendored(text: str) -> bool:
    """True when a diagnostic points into node_modules/.venv/.git (scanners that
    ignore .gitignore outside a git repo, e.g. ast-grep, report those)."""
    path = text.split(" ", 1)[0].split(":", 1)[0]
    return any(seg in SKIP_DIRS - {".cook"} for seg in path.split("/"))


RX_UV_OLD = re.compile(r"Required uv version `?([^`\s]+)`? does not match")


def uv_note(spec: str) -> str:
    m = re.match(r"^\s*(>=|>|==|~=|<=|<)?\s*(.+)$", spec)
    want = f"{m.group(1) or '>='} {m.group(2)}" if m else spec
    return f"cook: this project needs uv {want}; run `uv self update`."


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
SEV = {"error": "error", "warning": "warning", "warn": "warning", "info": "warning", "hint": "warning"}


def _loc_after(lines: list[str], i: int) -> str | None:
    for j in range(i + 1, min(i + 4, len(lines))):
        m = RX_LOC.match(lines[j])
        if m:
            return m.group(1)
    return None


def parse(output: str) -> tuple[list[tuple[str, str]], bool]:
    """Pull (severity, one-line text) diagnostics out of ESLint stylish, tsc,
    ruff (full/concise/format), ast-grep and ty output. Returns (diags,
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
        m = RX_REFORMAT.match(ln)
        if m:
            diags.append(("error", f"{m.group(1)}: not formatted (run the formatter)"))
            continue
        m = RX_RUST.match(ln)
        if m:
            sev = SEV.get(m.group(1))
            if sev:
                loc = _loc_after(lines, i)
                rule = f" ({m.group(2)})" if m.group(2) else ""
                diags.append((sev, f"{loc + ' ' if loc else ''}{sev} {m.group(3)}{rule}"))
            continue
        m = RX_RUFF.match(ln) or RX_NAMED.match(ln)
        if m and _loc_after(lines, i):
            diags.append(("error", f"{_loc_after(lines, i)} error {m.group(1)} {m.group(2)}"))
            continue
        m = RX_UNIX.match(ln)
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
    else:
        hint = ""
    return (f"`{rel}` is a protected tool config (cook stack `{part.get('stack', '?')}`). "
            f"Fix the code instead of loosening lint/type/test settings. {hint} "
            "If the config really must change, ask the user.").replace("  ", " ").strip()


def mode_pre(data: dict) -> int:
    proj = project_of(data)
    file = target_path(data)
    if not proj or not file:
        return 0
    root, lock = proj
    try:
        rel_root = file.relative_to(root).as_posix()
    except ValueError:
        return 0
    if glob_match(IMPLICIT_PROTECTED, rel_root):
        emit({"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "deny",
                                     "permissionDecisionReason": deny_reason(rel_root, {}, True)}})
        return 0
    hit = route(root, lock, file)
    if not hit:
        return 0
    part, rel = hit
    pats = [p for p in part.get("protectedFiles") or [] if isinstance(p, str)]
    if any(glob_match(p, rel) for p in pats):
        emit({"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "deny",
                                     "permissionDecisionReason": deny_reason(rel, part, False)}})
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


def mode_post(data: dict) -> int:
    proj = project_of(data)
    file = target_path(data)
    if not proj or not file or not file.is_file():
        return 0
    root, lock = proj
    hit = route(root, lock, file)
    if not hit:
        return 0
    part, rel = hit
    if not _wanted(rel, part):
        return 0
    proot = part_root(root, part)
    st = load_state(root)
    dirty = set(st.get("dirty", []))
    if str(part.get("root") or ".") not in dirty:
        st["dirty"] = sorted(dirty | {str(part.get("root") or ".")})
        save_state(root, st)
    cmds = part.get("commands") or {}
    env = tool_env(root, proot)
    session = str(data.get("session_id") or "")
    problems: list[str] = []
    notes: list[str] = []
    diags: list[tuple[str, str]] = []
    warn_only_ctx: list[tuple[str, str]] = []
    ran: dict[str, Result] = {}
    for name in ("lintFile", "floorFile"):
        tpl = cmds.get(name)
        if not isinstance(tpl, str) or not tpl.strip():
            continue
        cmd = tpl.replace("{file}", shlex.quote(rel))
        ran[name] = run_command(name, cmd, proot, env, POST_TIMEOUT)
    dedupe(ran.get("lintFile"), ran.get("floorFile"))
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
    jobs = []
    for part in parts:
        proot = part_root(root, part)
        if not proot.is_dir():
            continue
        env = tool_env(root, proot)
        for name in ("typecheck", "lint", "floor"):
            cmd = (part.get("commands") or {}).get(name)
            if isinstance(cmd, str) and cmd.strip():
                jobs.append((part, name, cmd, proot, env))
    if not jobs:
        return 0
    with ThreadPoolExecutor(max_workers=min(len(jobs), 4)) as ex:
        results = list(ex.map(lambda j: (j[0], run_command(j[1], j[2], j[3], j[4], STOP_TIMEOUT)), jobs))
    by_part: dict[int, dict[str, Result]] = {}
    for part, res in results:
        by_part.setdefault(id(part), {})[res.name] = res
    for rs in by_part.values():
        dedupe(rs.get("lint"), rs.get("floor"))
    session = str(data.get("session_id") or "")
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
    note = [uv_note(uv_spec)] if uv_spec and note_once(root, session, "uv-old") else []
    if not summary:
        if note:
            emit({"systemMessage": note[0]})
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
