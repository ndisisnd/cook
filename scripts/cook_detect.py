#!/usr/bin/env python3
"""cook part finding, custom stack detection and proof (v1.8.0).

`cook_stack.py setup` imports this module. It answers three questions about a
repo that cook may have no shipped stack for:

  find_parts(repo)            Which folders are separate projects ("parts")?
  detect(repo, part_root)     What checks does that folder already use?
                              Returns a candidate custom stack manifest.
  prove(repo, manifest)       Do those commands actually work here? Runs each
                              candidate once and keeps only working ones.

Detection is deterministic and data driven (`ROWS`, `TASK_TARGETS`): nothing is
guessed, and a folder with no checks is reported, never filled in (F1). Proof
tells a broken command (missing tool, missing script or target, no files to
check, time-out) apart from a working command that found problems; only the
first is dropped. `test` is never run (hooks never run tests, D4).

Stdlib only. Nothing is written to the repo, nothing is installed.

Usage (debugging)
-----------------
  cook_detect.py parts  [--project DIR]
  cook_detect.py detect [--project DIR] [--part ROOT]
  cook_detect.py prove  [--project DIR] [--part ROOT] [--timeout SEC]

Each prints JSON. Exit 0, or 1 on a bad argument.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import shlex
import shutil
import signal
import subprocess
import sys
import tempfile
import tomllib
from dataclasses import dataclass, field
from pathlib import Path

SLOTS = ("typecheck", "lint", "lintFile", "test")
CHECK_SLOTS = ("typecheck", "lint", "lintFile")  # at least one must survive (F1)
PROOF_TIMEOUT = 120

# F3: where parts are looked for, besides the root and each top-level folder.
GROUP_DIRS = ("apps", "packages", "services")
MARKERS = ("package.json", "go.mod", "pyproject.toml", "Cargo.toml")
# R1: weak python markers count only at the repo root; a docs/requirements.txt
# (for a docs build) is not a separate project.
ROOT_ONLY_MARKERS = ("setup.py", "requirements*.txt")
SKIP_DIRS = {"node_modules", ".git", ".venv", "venv", "vendor", "dist", "build", ".cook",
             "target", "__pycache__", "coverage"}

LOCKFILES = {
    "package-lock.json": "npm", "npm-shrinkwrap.json": "npm",
    "pnpm-lock.yaml": "pnpm", "yarn.lock": "yarn",
    "bun.lock": "bun", "bun.lockb": "bun",
}
PMS = ("npm", "pnpm", "yarn", "bun")

# Task-runner target / package.json script names per slot, in priority order.
TASK_TARGETS = {
    "typecheck": ("typecheck", "type-check", "check-types", "vet"),
    "lint": ("lint",),
    "test": ("test",),
}
# npm init's placeholder test script: it is not a test command.
PLACEHOLDER_TEST = re.compile(r"no test specified")

GLOBS = {
    "go": ["**/*.go"],
    "rust": ["**/*.rs"],
    "typescript": ["**/*.ts", "**/*.tsx", "**/*.mts", "**/*.cts",
                   "**/*.js", "**/*.jsx", "**/*.mjs", "**/*.cjs"],
    "javascript": ["**/*.js", "**/*.jsx", "**/*.mjs", "**/*.cjs"],
    "python": ["**/*.py", "**/*.pyi"],
}

# gofmt -l prints the unformatted files; each becomes "Would reformat: X", a
# line the cook hook already parses into a diagnostic. The whole-part check
# skips what `go ./...` skips (R9): vendor/, testdata/, hidden and _ folders,
# plus node_modules. The file check runs gofmt AND `go vet` on the file's
# package and reports both (B2).
GO_BUILD = "go build -o /dev/null ./..."
GOFMT_ALL = ("out=$(find . \\( -name vendor -o -name testdata -o -name node_modules "
             "-o -name '.?*' -o -name '_*' \\) -prune -o -type f -name '*.go' -exec gofmt -l {} +) "
             '&& [ -z "$out" ] || '
             '{ printf \'%s\\n\' "$out" | sed -e \'/^$/d\' -e \'s|^\\./||\' -e \'s/^/Would reformat: /\'; exit 1; }')
GOFMT_FILE = ('r=0; [ -z "$(gofmt -l {file})" ] || { echo "Would reformat: "{file}; r=1; }; '
              'go vet "./$(dirname {file})" || r=1; exit $r')


# --------------------------------------------------------------------------
# small helpers


def _read_json(path: Path):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def _read_toml(path: Path) -> dict:
    try:
        return tomllib.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def _visible_dirs(folder: Path) -> list[Path]:
    try:
        kids = sorted(p for p in folder.iterdir() if p.is_dir() and not p.is_symlink())
    except OSError:
        return []
    return [p for p in kids if not p.name.startswith(".") and p.name not in SKIP_DIRS]


def _existing(folder: Path, names) -> list[str]:
    out: list[str] = []
    for n in names:
        out += sorted(p.name for p in folder.glob(n) if p.is_file())
    return list(dict.fromkeys(out))


def _markers(folder: Path, at_root: bool = False) -> list[str]:
    found = [m for m in MARKERS if (folder / m).is_file()]
    if at_root:
        found += _existing(folder, ROOT_ONLY_MARKERS)
    return sorted(dict.fromkeys(found))


def _is_workspace_root(folder: Path) -> bool:
    pkg = _read_json(folder / "package.json")
    if isinstance(pkg, dict) and pkg.get("workspaces"):
        return True
    if (folder / "pnpm-workspace.yaml").is_file() or (folder / "go.work").is_file():
        return True
    return "workspace" in _read_toml(folder / "Cargo.toml")


def _deps(pkg: dict) -> set[str]:
    names: set[str] = set()
    for key in ("dependencies", "devDependencies", "peerDependencies", "optionalDependencies"):
        if isinstance(pkg.get(key), dict):
            names |= set(pkg[key])
    return names


def slug(part_root: str) -> str:
    """Folder name of a custom stack under .cook/stacks/: `/` -> `-`, root -> `root`."""
    r = part_root.strip("/")
    return "root" if r in ("", ".") else r.replace("/", "-")


def stack_name(part_root: str) -> str:
    s = re.sub(r"[^a-z0-9-]+", "-", slug(part_root).lower()).strip("-")
    return f"custom-{s or 'part'}"


# --------------------------------------------------------------------------
# find_parts (F3)


def find_parts(repo: Path) -> list[dict]:
    """The folders of `repo` that are their own project: the root, each
    top-level folder and each folder in apps/, packages/, services/ that holds
    a project file (setup.py / requirements*.txt count only at the root). A workspace root is dropped when a part sits under it. No
    project file anywhere -> one root part with no markers."""
    repo = Path(repo)
    folders = [repo]
    for d in _visible_dirs(repo):
        folders.append(d)
        if d.name in GROUP_DIRS:
            folders += _visible_dirs(d)
    found = []
    for f in dict.fromkeys(folders):
        marks = _markers(f, at_root=f == repo)
        if marks:
            root = "." if f == repo else f.relative_to(repo).as_posix()
            found.append({"root": root, "markers": marks, "workspaceRoot": _is_workspace_root(f)})

    def under(child: str, parent: str) -> bool:
        return child != parent and (parent == "." or child.startswith(parent + "/"))

    parts = [p for p in found
             if not (p["workspaceRoot"] and any(under(q["root"], p["root"]) for q in found))]
    if not parts:
        return [{"root": ".", "markers": [], "workspaceRoot": _is_workspace_root(repo)}]
    return sorted(parts, key=lambda p: (p["root"] != ".", p["root"]))


# --------------------------------------------------------------------------
# detect


@dataclass
class Candidate:
    slot: str
    command: str
    source: str                                         # detectedFrom label
    globs: list[str] = field(default_factory=list)      # lintFile: files it accepts
    protects: list[str] = field(default_factory=list)   # configs the tool reads (P3)


def package_manager(repo: Path, folder: Path) -> str:
    """The part's own lockfile, then the repo root's (workspace monorepos), then
    `packageManager` in package.json, else npm."""
    for base in dict.fromkeys([folder, repo]):
        found = sorted({pm for f, pm in LOCKFILES.items() if (base / f).exists()})
        if len(found) == 1:
            return found[0]
    for base in dict.fromkeys([folder, repo]):
        pkg = _read_json(base / "package.json")
        declared = str(pkg.get("packageManager", "")).split("@")[0] if isinstance(pkg, dict) else ""
        if declared in PMS:
            return declared
    return "npm"


def _first_file(folder: Path, names) -> Path | None:
    """First of `names` that exists, by its real spelling (macOS disks ignore case)."""
    try:
        real = {p.name for p in folder.iterdir() if p.is_file()}
    except OSError:
        return None
    for n in names:
        if n in real:
            return folder / n
    return None


def makefile_targets(folder: Path) -> tuple[str, set[str]] | None:
    path = _first_file(folder, ("GNUmakefile", "makefile", "Makefile"))
    if not path:
        return None
    targets: set[str] = set()
    for ln in path.read_text(encoding="utf-8", errors="replace").splitlines():
        if ln.startswith(("\t", " ", "#", ".")):
            continue
        m = re.match(r"^([A-Za-z0-9_][\w.\- ]*?)\s*::?(?!=)", ln)
        if m:
            targets.update(m.group(1).split())
    return path.name, targets


def taskfile_targets(folder: Path) -> tuple[str, set[str]] | None:
    path = _first_file(folder, ("Taskfile.yml", "Taskfile.yaml", "taskfile.yml", "taskfile.yaml"))
    if not path:
        return None
    targets: set[str] = set()
    indent = None
    in_tasks = False
    for ln in path.read_text(encoding="utf-8", errors="replace").splitlines():
        if not ln.strip() or ln.lstrip().startswith("#"):
            continue
        if not ln[0].isspace():
            in_tasks = ln.rstrip() == "tasks:"
            indent = None
            continue
        if not in_tasks:
            continue
        lead = len(ln) - len(ln.lstrip())
        indent = lead if indent is None else indent
        if lead == indent:
            m = re.match(r"^\s*['\"]?([\w:.-]+)['\"]?\s*:", ln)
            if m:
                targets.add(m.group(1))
    return path.name, targets


def _task_rows(repo: Path, folder: Path) -> list[Candidate]:
    """Project task runners: Makefile, Taskfile, package.json scripts."""
    runners = []
    for runner, found in (("make", makefile_targets(folder)), ("task", taskfile_targets(folder))):
        if found:
            runners.append((runner, found))
    pkg = _read_json(folder / "package.json")
    scripts = pkg.get("scripts") if isinstance(pkg, dict) else None
    if isinstance(scripts, dict):
        names = {k for k, v in scripts.items() if isinstance(v, str) and v.strip()
                 and not (k == "test" and PLACEHOLDER_TEST.search(v))}
        runners.append((f"{package_manager(repo, folder)} run", ("package.json", names)))
    rows = []
    for slot, wanted in TASK_TARGETS.items():
        for runner, (label, targets) in runners:
            for t in wanted:
                if t in targets:
                    rows.append(Candidate(slot, f"{runner} {t}", f"{label}:{t}"))
    return rows


def _go_rows(folder: Path) -> list[Candidate]:
    if not (folder / "go.mod").is_file():
        return []
    golangci = _existing(folder, [".golangci.yml", ".golangci.yaml", ".golangci.toml", ".golangci.json"])
    # -o /dev/null: with one main package, plain `go build ./...` writes a binary into the part.
    rows = [Candidate("typecheck", GO_BUILD, "go.mod")]
    if golangci:
        rows.append(Candidate("lint", "golangci-lint run", golangci[0], protects=golangci))
    rows += [
        Candidate("lint", "go vet ./...", "go.mod"),
        Candidate("lint", GOFMT_ALL, "go.mod"),
        Candidate("lintFile", GOFMT_FILE, "go.mod", globs=GLOBS["go"]),
        Candidate("test", "go test ./...", "go.mod"),
    ]
    return rows


def _rust_rows(folder: Path) -> list[Candidate]:
    cargo = folder / "Cargo.toml"
    if not cargo.is_file():
        return []
    edition = str((_read_toml(cargo).get("package") or {}).get("edition") or "2021")
    if not re.fullmatch(r"\d{4}", edition):
        edition = "2021"
    fmt_conf = _existing(folder, ["rustfmt.toml", ".rustfmt.toml"])
    clippy_conf = _existing(folder, ["clippy.toml", ".clippy.toml"])
    return [
        Candidate("typecheck", "cargo check", "Cargo.toml"),
        Candidate("lint", "cargo clippy -- -D warnings", "Cargo.toml", protects=clippy_conf),
        Candidate("lint", "cargo fmt --check", "Cargo.toml", protects=fmt_conf),
        Candidate("lintFile", f"rustfmt --check --edition {edition} {{file}}", "Cargo.toml",
                  globs=GLOBS["rust"], protects=fmt_conf),
        Candidate("test", "cargo test", "Cargo.toml"),
    ]


def _node_rows(folder: Path) -> list[Candidate]:
    pkg = _read_json(folder / "package.json")
    if not isinstance(pkg, dict):
        return []
    deps = _deps(pkg)
    lang = "typescript" if ("typescript" in deps or (folder / "tsconfig.json").is_file()) else "javascript"
    rows = []
    if "typescript" in deps and (folder / "tsconfig.json").is_file():
        rows.append(Candidate("typecheck", "tsc --noEmit", "package.json:typescript",
                              protects=_existing(folder, ["tsconfig*.json"])))
    eslint_conf = _existing(folder, ["eslint.config.*", ".eslintrc", ".eslintrc.*"])
    if "eslint" in deps and (eslint_conf or "eslintConfig" in pkg):
        label = eslint_conf[0] if eslint_conf else "package.json:eslintConfig"
        rows.append(Candidate("lint", "eslint .", label, protects=eslint_conf))
        rows.append(Candidate("lintFile", "eslint {file}", label, globs=GLOBS[lang], protects=eslint_conf))
    return rows


def _python_rows(folder: Path) -> list[Candidate]:
    tool = _read_toml(folder / "pyproject.toml").get("tool")
    tool = tool if isinstance(tool, dict) else {}
    rows = []
    ruff_files = _existing(folder, ["ruff.toml", ".ruff.toml"])
    if "ruff" in tool or ruff_files:
        label = ruff_files[0] if ruff_files else "pyproject.toml:tool.ruff"
        rows.append(Candidate("lint", "ruff check .", label, protects=ruff_files))
        rows.append(Candidate("lintFile", "ruff check {file}", label, globs=GLOBS["python"],
                              protects=ruff_files))
    mypy_files = _existing(folder, ["mypy.ini", ".mypy.ini"])
    if "mypy" in tool or mypy_files:
        rows.append(Candidate("typecheck", "mypy .", mypy_files[0] if mypy_files else "pyproject.toml:tool.mypy",
                              protects=mypy_files))
    pyright_files = _existing(folder, ["pyrightconfig.json"])
    if "pyright" in tool or pyright_files:
        rows.append(Candidate("typecheck", "pyright",
                              pyright_files[0] if pyright_files else "pyproject.toml:tool.pyright",
                              protects=pyright_files))
    pytest_files = _existing(folder, ["pytest.ini"])
    if "pytest" in tool or pytest_files:
        rows.append(Candidate("test", "pytest", pytest_files[0] if pytest_files else "pyproject.toml:tool.pytest"))
    return rows


# Toolchain defaults implied by the project files, tried after the task runners.
# v1.9.0+ adds rows here (one function per ecosystem).
ROWS = (_go_rows, _rust_rows, _node_rows, _python_rows)


def _languages(folder: Path) -> list[str]:
    langs = []
    if (folder / "go.mod").is_file():
        langs.append("go")
    if (folder / "Cargo.toml").is_file():
        langs.append("rust")
    pkg = _read_json(folder / "package.json")
    if isinstance(pkg, dict):
        ts = "typescript" in _deps(pkg) or (folder / "tsconfig.json").is_file()
        langs.append("typescript" if ts else "javascript")
    if _existing(folder, ["pyproject.toml", "setup.py", "requirements*.txt"]):
        langs.append("python")
    return langs


def _collect(repo: Path, part_root: str) -> tuple[list[str], list[Candidate]]:
    folder = Path(repo) / part_root
    rows = _task_rows(Path(repo), folder)
    for fn in ROWS:
        rows += fn(folder)
    seen: set[tuple[str, str]] = set()
    unique = []
    for c in rows:
        if (c.slot, c.command) not in seen:
            seen.add((c.slot, c.command))
            unique.append(c)
    return _languages(folder), unique


def detect(repo: Path, part_root: str) -> dict:
    """Candidate custom stack for `part_root` (no proof, no repoId yet).
    `commands` holds the first candidate per slot; `candidates` all of them in
    priority order (task runners first, then toolchain defaults)."""
    langs, rows = _collect(Path(repo), part_root)
    candidates = {s: [c.command for c in rows if c.slot == s] for s in SLOTS}
    candidates = {s: v for s, v in candidates.items() if v}
    globs: list[str] = []
    for lang in langs:
        globs += [g for g in GLOBS[lang] if g not in globs]
    protects: list[str] = []
    for c in rows:
        protects += [p for p in c.protects if p not in protects]
    return {
        "name": stack_name(part_root),
        "version": "1",
        "source": "custom",
        "partRoot": part_root,
        "language": langs[0] if langs else "unknown",
        "detectedFrom": list(dict.fromkeys(c.source for c in rows)),
        "commands": {s: v[0] for s, v in candidates.items()},
        "fileGlobs": globs,
        "protectedFiles": protects,
        "candidates": candidates,
    }


# --------------------------------------------------------------------------
# prove


def tool_env(repo: Path, folder: Path) -> dict:
    """Same lookup as cook_hook.tool_env: the part's (then the repo's)
    node_modules/.bin and .venv/bin first on PATH, colours off."""
    env = dict(os.environ)
    extra = []
    for base in dict.fromkeys([folder, repo]):
        for sub in ("node_modules/.bin", ".venv/bin"):
            if (base / sub).is_dir():
                extra.append(str(base / sub))
    env["PATH"] = os.pathsep.join(extra + [env.get("PATH", "")])
    env.update({"NO_COLOR": "1", "FORCE_COLOR": "0", "CLICOLOR": "0", "TERM": "dumb"})
    return env


def proof_env(repo: Path, folder: Path, scratch: Path) -> dict:
    """tool_env plus the proof-only settings. Used for proof runs only: the
    saved commands and the hooks run in the project's normal environment.

    R7: Go never touches the network: no toolchain download (a go line newer
    than the installed Go then fails with "requires go", which drops the
    command), no module download, no go.mod/go.sum rewrite.
    R8: tool caches that land in the project by default go to `scratch`
    (a temp folder deleted after proof)."""
    env = tool_env(repo, folder)
    env["GOTOOLCHAIN"] = "local"
    env["GOPROXY"] = "off"
    # A vendor/ folder makes Go default to -mod=vendor (offline already); leave it.
    if not (folder / "vendor" / "modules.txt").is_file():
        flags = [f for f in env.get("GOFLAGS", "").split() if not f.startswith("-mod=")]
        env["GOFLAGS"] = " ".join(flags + ["-mod=readonly"])
    env["CARGO_TARGET_DIR"] = str(scratch / "cargo-target")
    env["MYPY_CACHE_DIR"] = str(scratch / "mypy-cache")
    env["RUFF_CACHE_DIR"] = str(scratch / "ruff-cache")
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    return env


@dataclass
class Run:
    rc: int | None
    output: str
    timed_out: bool = False
    start_error: str | None = None


def run(cmd: str, cwd: Path, env: dict, timeout: int) -> Run:
    try:
        proc = subprocess.Popen(cmd, shell=True, cwd=str(cwd), env=env, stdin=subprocess.DEVNULL,
                                stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                start_new_session=True)
    except OSError as e:
        return Run(None, "", start_error=str(e))
    try:
        out, _ = proc.communicate(timeout=timeout)
    except subprocess.TimeoutExpired:
        try:
            os.killpg(proc.pid, signal.SIGKILL)
        except OSError:
            proc.kill()
        out, _ = proc.communicate()
        return Run(None, out.decode("utf-8", "replace"), timed_out=True)
    return Run(proc.returncode, out.decode("utf-8", "replace"))


# A command is BROKEN (dropped) when its output says the command itself could
# not do its job: the tool, script or target does not exist, there was nothing
# to check, or the tool could not load its own config. Each entry is
# (regex, one-line reason). Checked whatever the exit code. Anything else that
# exits non-zero with output counts as FINDINGS (kept): a linter or compiler
# reporting problems in the code is the command working. The patterns are
# deliberately specific (no bare "not found") so a finding's message never
# matches.
NOT_FOUND = [
    (re.compile(r"(?m)^(?:\S+: )?(?:(?:line )?\d+: )?([\w@./+-]+): (?:command )?not found\s*$"),
     "command not found: {0}"),
    (re.compile(r"command not found: ([\w@./+-]+)"), "command not found: {0}"),
    (re.compile(r"command not found"), "command not found"),
]
BROKEN = NOT_FOUND + [
    (re.compile(r"No rule to make target [`']?([^'`\s]+?)'?[,.]?\s"), "make has no target {0}"),
    # R6: make running a recipe program that is not installed (no shell involved).
    (re.compile(r"(?m)^g?make(?:\[\d+\])?: ([\w@./+-]+): No such file or directory\s*$"),
     "command not found: {0}"),
    (re.compile(r"(?m)^g?make(?:\[\d+\])?: ([\w@./+-]+): Command not found\s*$"),
     "command not found: {0}"),
    (re.compile(r"(?m)^g?make(?:\[\d+\])?: \*\*\* No rule to make target"), "make has no such target"),
    (re.compile(r"spawn ([\w@./+-]+) ENOENT"), "command not found: {0}"),
    (re.compile(r"(?m)^npm (?:ERR!|error) (?:code|errno) ENOENT"), "npm could not find a file or program (ENOENT)"),
    (re.compile(r"toolchain not available"), "needs a Go toolchain that is not installed"),
    (re.compile(r"module lookup disabled by GOPROXY=off"),
     "Go modules are not downloaded yet (run `go mod download`, then set up again)"),
    (re.compile(r"Missing script:? \"?([\w:.-]+)"), "package.json has no script {0}"),
    (re.compile(r"Couldn't find a script named \"?([\w:.-]+)"), "package.json has no script {0}"),
    (re.compile(r"Script not found \"?([\w:.-]+)"), "package.json has no script {0}"),
    (re.compile(r"error Command \"([\w:.-]+)\" not found"), "package.json has no script {0}"),
    (re.compile(r"[Tt]ask \"([^\"]+)\" (?:does not exist|not found)"), "Taskfile has no task {0}"),
    (re.compile(r"(?i)unknown command"), "unknown command"),
    (re.compile(r"no such command: `?([\w-]+)"), "tool not installed: {0}"),
    (re.compile(r"no Go files"), "no Go files"),
    (re.compile(r"matched no packages|no packages to vet"), "no Go packages to check"),
    (re.compile(r"go\.mod requires go >= ?([\w.]+)"), "needs go {0}, newer than the installed Go"),
    (re.compile(r"cannot find main module"), "no go.mod for this folder"),
    (re.compile(r"ESLint couldn't find (?:an eslint\.config|a configuration)"), "ESLint has no config"),
    (re.compile(r"Oops! Something went wrong!"), "ESLint crashed (config or plugin error)"),
    (re.compile(r"error TS18003"), "TypeScript found no input files"),
    (re.compile(r"error TS50\d\d"), "TypeScript config error"),
    (re.compile(r"(?m)^ruff failed"), "ruff could not start (config error)"),
    (re.compile(r"There are no \.py\[?i?\]? files"), "no Python files"),
    (re.compile(r"(?m)^ModuleNotFoundError: No module named '([\w.]+)'"), "tool not installed: {0}"),
    (re.compile(r"can't load config|Can't read config"), "linter config could not be loaded"),
    (re.compile(r"could not find `Cargo\.toml`"), "no Cargo.toml for this folder"),
    (re.compile(r"(?mi)^(?:error: )?(?:unknown|unrecognized|invalid) (?:option|flag|argument)"),
     "the tool rejected its arguments"),
    (re.compile(r"\A\s*[Uu]sage:"), "the tool printed its usage instead of checking"),
]


def classify(res: Run, timeout: int) -> tuple[str, str | None]:
    """("passed" | "findings" | "dropped", reason). Conservative both ways:
    only a clear sign that the command itself cannot run drops it, and a
    silent failure is not trusted as findings."""
    if res.start_error:
        return "dropped", f"could not start: {res.start_error}"
    if res.timed_out:
        return "dropped", f"timed out after {timeout}s"
    out = res.output
    if res.rc in (126, 127):
        reason = "command not found" if res.rc == 127 else "not executable (permission denied)"
        for rx, why in NOT_FOUND:
            m = rx.search(out)
            if m:
                reason = why.format(*m.groups())
                break
        return "dropped", f"exit {res.rc}: {reason}"
    for rx, why in BROKEN:
        m = rx.search(out)
        if m:
            return "dropped", f"exit {res.rc}: {why.format(*m.groups())}"
    if res.rc == 0:
        return "passed", None
    if res.rc is not None and res.rc < 0:
        return "dropped", f"killed by signal {-res.rc}"
    if not out.strip():
        return "dropped", f"exit {res.rc} with no output: cannot tell problems in the code from a broken command"
    return "findings", None


def _files(folder: Path) -> list[str]:
    """Files of the part, part-relative: `git ls-files` when it works, else a walk."""
    try:
        p = subprocess.run(["git", "ls-files", "-z", "--cached", "--others", "--exclude-standard", "--", "."],
                           cwd=str(folder), capture_output=True, timeout=30)
        if p.returncode == 0:
            names = [n for n in p.stdout.decode("utf-8", "replace").split("\0") if n]
            names = [n for n in names if (folder / n).is_file()]
            if names:
                return names
    except (OSError, subprocess.SubprocessError):
        pass
    out = []
    for dirpath, dirnames, filenames in os.walk(folder):
        dirnames[:] = sorted(d for d in dirnames if not d.startswith(".") and d not in SKIP_DIRS)
        for f in filenames:
            out.append((Path(dirpath) / f).relative_to(folder).as_posix())
    return out


def _glob_match(pattern: str, rel: str) -> bool:
    rx = (re.escape(pattern).replace(r"\*\*/", "(?:.*/)?").replace(r"\*\*", ".*")
          .replace(r"\*", "[^/]*").replace(r"\?", "[^/]"))
    return re.fullmatch(rx, rel) is not None


TEST_FILE = re.compile(r"(^|/)(tests?|__tests__)/|[._-]test\.|_test\.go$|(^|/)test_")


def sample_file(folder: Path, globs: list[str]) -> str | None:
    """One file to try lintFile on: non-test first, then shallowest, then by name."""
    hits = [f for f in _files(folder)
            if not any(seg in SKIP_DIRS or seg.startswith(".") for seg in f.split("/")[:-1])
            and any(_glob_match(g, f) for g in globs)]
    if not hits:
        return None
    return sorted(hits, key=lambda f: (bool(TEST_FILE.search(f)), f.count("/"), f))[0]


def prove(repo: Path, manifest: dict, timeout: int = PROOF_TIMEOUT) -> dict:
    """Run each candidate once (cwd = part root) and keep the first usable one
    per slot. Returns the final manifest with `proof` and `dropped`, or
    {"skipped": True, "reason": ...} when no typecheck/lint/lintFile survives.
    Either way `leftovers` lists files the runs left in the part (R8), for
    setup to show; it is not part of the saved stack file. Proof runs use
    proof_env (offline Go, caches in a temp folder); the saved commands do not."""
    repo = Path(repo)
    part_root = str(manifest.get("partRoot") or ".")
    folder = repo / part_root
    meta = {(c.slot, c.command): c for c in _collect(repo, part_root)[1]}
    cands = manifest.get("candidates") or {s: [c] for s, c in (manifest.get("commands") or {}).items()}
    scratch = Path(tempfile.mkdtemp(prefix="cook-proof-"))
    before = _snapshot(folder)
    try:
        result = _prove(repo, manifest, folder, part_root, meta, cands,
                        proof_env(repo, folder, scratch), timeout)
    finally:
        shutil.rmtree(scratch, ignore_errors=True)
    # R8: report (never delete) anything the proof runs left in the part.
    result["leftovers"] = sorted(_snapshot(folder) - before)
    return result


def _snapshot(folder: Path) -> set[str]:
    """The part's top-level entries plus every untracked or ignored path git
    lists (folders collapsed, `name/`), part-relative."""
    names: set[str] = set()
    try:
        names = {p.name + ("/" if p.is_dir() else "") for p in folder.iterdir()}
    except OSError:
        pass
    try:
        p = subprocess.run(["git", "ls-files", "-z", "--others", "--directory", "--", "."],
                           cwd=str(folder), capture_output=True, timeout=30)
        if p.returncode == 0:
            names |= {n for n in p.stdout.decode("utf-8", "replace").split("\0") if n}
    except (OSError, subprocess.SubprocessError):
        pass
    return names


def _prove(repo: Path, manifest: dict, folder: Path, part_root: str, meta: dict, cands: dict,
           env: dict, timeout: int) -> dict:
    cache: dict[str, tuple[str, str | None]] = {}
    commands: dict[str, str] = {}
    proof: dict[str, str] = {}
    dropped: list[dict] = []
    protects: list[str] = []
    lint_globs: list[str] | None = None
    for slot in SLOTS:
        for cmd in cands.get(slot) or []:
            if slot == "test":  # never run (D4)
                commands[slot], proof[slot] = cmd, "not-run"
                break
            info = meta.get((slot, cmd)) or Candidate(slot, cmd, "")
            real = cmd
            if slot == "lintFile":
                target = sample_file(folder, info.globs or list(manifest.get("fileGlobs") or []))
                if not target:
                    dropped.append({"slot": slot, "command": cmd, "reason": "no matching file to try it on"})
                    continue
                real = cmd.replace("{file}", shlex.quote(target))
            if real not in cache:
                cache[real] = classify(run(real, folder, env, timeout), timeout)
            verdict, reason = cache[real]
            if verdict == "dropped":
                dropped.append({"slot": slot, "command": cmd, "reason": reason})
                continue
            commands[slot], proof[slot] = cmd, verdict
            protects += [p for p in info.protects if p not in protects]
            if slot == "lintFile" and info.globs:
                lint_globs = list(info.globs)
            break
    if not any(s in commands for s in CHECK_SLOTS):
        if not any(cands.get(s) for s in CHECK_SLOTS):
            why = "no linter, type checker or task-runner target was detected"
        else:
            why = f"{len(dropped)} detected command(s) did not work here"
        return {"skipped": True, "reason": f"no checks found: {why}", "partRoot": part_root,
                "dropped": dropped}
    out = {k: v for k, v in manifest.items() if k not in ("candidates", "proof", "dropped")}
    out["commands"] = commands
    out["proof"] = proof
    out["dropped"] = dropped
    out["protectedFiles"] = protects
    if lint_globs:  # lintFile only understands its own file types
        out["fileGlobs"] = lint_globs
    if not out.get("fileGlobs"):
        out["fileGlobs"] = ["**/*"]
    return out


# --------------------------------------------------------------------------
# CLI (debugging)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Find parts, detect and prove custom stacks.")
    ap.add_argument("mode", choices=("parts", "detect", "prove"))
    ap.add_argument("--project", type=Path, default=Path.cwd())
    ap.add_argument("--part", default=".")
    ap.add_argument("--timeout", type=int, default=PROOF_TIMEOUT)
    args = ap.parse_args(argv)
    repo = args.project.resolve()
    if not (repo / args.part).is_dir():
        print(f"cook_detect: no folder {repo / args.part}", file=sys.stderr)
        return 1
    if args.mode == "parts":
        result = find_parts(repo)
    elif args.mode == "detect":
        result = detect(repo, args.part)
    else:
        result = prove(repo, detect(repo, args.part), args.timeout)
    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
