#!/usr/bin/env python3
"""cook part finding, custom stack detection and proof (v1.8.0, widened in v1.9.0).

`cook_stack.py setup` imports this module. It answers these questions about a
repo, including repos cook has no shipped stack for:

  find_parts(repo)            Which folders are separate projects ("parts"),
                              and what kind is each (web, python, flutter...)?
  detect(repo, part_root)     What checks does that folder already use?
                              Returns a candidate custom stack manifest.
  prove(repo, manifest)       Do those commands actually work here? Runs each
                              candidate once, keeps only working ones and
                              counts the issues each one reports.
  prove_other(...)            The same proof for a command the user typed (D7).
  read_harness(repo, root)    What the user already runs: Claude Code hooks,
                              formatter, commit and CI checks, instruction files.
  count_issues(output)        Issues per rule in one check's output.
  floor_evidence(...)         Where cook's floor rules would fire (ast-grep).
  kit_suggestions(repo, part) Which shelf kits fit a mobile part.

Detection is deterministic and data driven (`ROWS`, `TASK_TARGETS`,
`HOOK_JOBS`, `RUN_TOOLS`): nothing is guessed, and a folder with no checks is
reported, never filled in (F1). Proof tells a broken command (missing tool,
missing script or target, no files to check, time-out) apart from a working
command that found problems; only the first is dropped. `test` is never run
(hooks never run tests, D4).

Stdlib only. Nothing is written to the repo, nothing is installed, nothing
asks a question (D4).

Usage (debugging)
-----------------
  cook_detect.py parts   [--project DIR]
  cook_detect.py detect  [--project DIR] [--part ROOT]
  cook_detect.py prove   [--project DIR] [--part ROOT] [--timeout SEC]
  cook_detect.py harness [--project DIR] [--part ROOT]
  cook_detect.py kits    [--project DIR] [--part ROOT]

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

COOK_ROOT = Path(__file__).resolve().parents[1]   # kits/ and standards/ (kit sources)

SLOTS = ("typecheck", "lint", "lintFile", "format", "test")
CHECK_SLOTS = ("typecheck", "lint", "lintFile")  # at least one must survive (F1)
COUNT_SLOTS = ("typecheck", "lint", "format")   # whole-project runs: their issues are counted
PROOF_TIMEOUT = 120

# F3: where parts are looked for, besides the root and each top-level folder.
GROUP_DIRS = ("apps", "packages", "services")
GRADLE_MARKERS = ("build.gradle", "build.gradle.kts", "settings.gradle", "settings.gradle.kts")
MARKERS = ("package.json", "go.mod", "pyproject.toml", "Cargo.toml", "pubspec.yaml", "Package.swift",
           *GRADLE_MARKERS)
DIR_MARKERS = ("*.xcodeproj", "*.xcworkspace")   # Xcode: folders, not files
# R1: weak python markers count only at the repo root; a docs/requirements.txt
# (for a docs build) is not a separate project.
ROOT_ONLY_MARKERS = ("setup.py", "requirements*.txt")
SKIP_DIRS = {"node_modules", ".git", ".venv", "venv", "vendor", "dist", "build", ".cook",
             "target", "__pycache__", "coverage", "Pods", "Carthage", "DerivedData"}
# Folders that are bundles, not projects (an .xcodeproj is a marker, never a part).
BUNDLE_SUFFIXES = (".xcodeproj", ".xcworkspace", ".xcassets", ".app", ".framework", ".bundle", ".lproj")

# Part kinds (Facts `kind`). A mobile app owns these folders: they are never
# separate parts (React Native's and Flutter's ios/ and android/).
OWNED_DIRS = {
    "react-native": ("ios", "android"),
    "flutter": ("ios", "android", "macos", "linux", "windows", "web"),
}
RN_DEPS = ("react-native", "expo")
WEB_DEPS = ("react", "react-dom", "next", "vite", "vue", "svelte", "@sveltejs/kit", "@angular/core",
            "solid-js", "astro", "preact", "nuxt", "@remix-run/react")
# Packages that teach ESLint to read .vue files.
VUE_ESLINT = {"eslint-plugin-vue", "vue-eslint-parser", "@nuxt/eslint", "@nuxt/eslint-config", "@antfu/eslint-config"}
FLUTTER_SDK = re.compile(r"(?m)^\s+sdk:\s*['\"]?flutter\b")

LOCKFILES = {
    "package-lock.json": "npm", "npm-shrinkwrap.json": "npm",
    "pnpm-lock.yaml": "pnpm", "yarn.lock": "yarn",
    "bun.lock": "bun", "bun.lockb": "bun",
}
PMS = ("npm", "pnpm", "yarn", "bun")

# Task-runner target / package.json script names per slot, in priority order
# (D7.3). `format` is never run per edit and never fixes: a bare `format`
# target counts only when its command is a check-only form (CHECK_ONLY).
TASK_TARGETS = {
    "typecheck": ("typecheck", "type-check", "check-types", "tsc", "types", "vet"),
    "lint": ("lint", "lint:check", "check"),
    "format": ("format:check", "fmt:check", "format-check", "fmt-check", "format"),
    "test": ("test",),
}
NEEDS_CHECK_FORM = {"format"}
CHECK_ONLY = re.compile(r"--check\b|--list-different\b|(?:^|\s)-l(?:\s|$)")
# npm init's placeholder test script: it is not a test command.
PLACEHOLDER_TEST = re.compile(r"no test specified")

GLOBS = {
    "go": ["**/*.go"],
    "rust": ["**/*.rs"],
    "typescript": ["**/*.ts", "**/*.tsx", "**/*.mts", "**/*.cts",
                   "**/*.js", "**/*.jsx", "**/*.mjs", "**/*.cjs"],
    "javascript": ["**/*.js", "**/*.jsx", "**/*.mjs", "**/*.cjs"],
    "python": ["**/*.py", "**/*.pyi"],
    "dart": ["**/*.dart"],
    "swift": ["**/*.swift"],
    "kotlin": ["**/*.kt", "**/*.kts"],
    "java": ["**/*.java"],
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

# rustfmt on a path also checks the file's child modules; on stdin it checks one file, but exits 0
# even when that file is not formatted. So the printed name decides, not the exit code.
RUSTFMT_FILE = ('r=0; out=$(rustfmt --check -l --edition {edition} < {file}) || r=$?; '
                '[ -z "$out" ] || { echo "Would reformat: "{file}; r=1; }; exit $r')

DART_FORMAT = "dart format --output=none --set-exit-if-changed ."
SWIFT_FORMAT = "swift format lint --strict --recursive ."   # --strict: findings fail (shelf rule)

# Proof-only rewrites (the saved command keeps its plain form): Gradle never
# downloads in a dry run, `flutter analyze` never runs `pub get`.
PROOF_REWRITES = (
    (re.compile(r"^(\./gradlew|gradle)(?=\s)"), r"\1 --offline"),
    (re.compile(r"^(flutter analyze)\b(?!.*--no-pub)"), r"\1 --no-pub"),
)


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


def _read_text(path: Path) -> str:
    try:
        return path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return ""


def _visible_dirs(folder: Path) -> list[Path]:
    try:
        kids = sorted(p for p in folder.iterdir() if p.is_dir() and not p.is_symlink())
    except OSError:
        return []
    return [p for p in kids if not p.name.startswith(".") and p.name not in SKIP_DIRS
            and not p.name.endswith(BUNDLE_SUFFIXES)]


def _existing(folder: Path, names) -> list[str]:
    out: list[str] = []
    for n in names:
        out += sorted(p.name for p in folder.glob(n) if p.is_file())
    return list(dict.fromkeys(out))


def _dir_markers(folder: Path) -> list[str]:
    out: list[str] = []
    for n in DIR_MARKERS:
        out += sorted(p.name for p in folder.glob(n) if p.is_dir())
    return out


def _markers(folder: Path, at_root: bool = False) -> list[str]:
    found = [m for m in MARKERS if (folder / m).is_file()] + _dir_markers(folder)
    if at_root:
        found += _existing(folder, ROOT_ONLY_MARKERS)
    return sorted(dict.fromkeys(found))


def _is_workspace_root(folder: Path) -> bool:
    pkg = _read_json(folder / "package.json")
    if isinstance(pkg, dict) and pkg.get("workspaces"):
        return True
    if any((folder / f).is_file() for f in ("pnpm-workspace.yaml", "go.work", "melos.yaml")):
        return True
    if re.search(r"(?m)^workspace:", _read_text(folder / "pubspec.yaml")):  # Dart pub workspaces
        return True
    return "workspace" in _read_toml(folder / "Cargo.toml")


def _deps(pkg: dict) -> set[str]:
    names: set[str] = set()
    for key in ("dependencies", "devDependencies", "peerDependencies", "optionalDependencies"):
        if isinstance(pkg.get(key), dict):
            names |= set(pkg[key])
    return names


def _is_flutter(folder: Path) -> bool:
    return bool(FLUTTER_SDK.search(_read_text(folder / "pubspec.yaml")))


def part_kind(folder: Path) -> str:
    """web|python|go|rust|node|flutter|dart|swift|android|jvm|react-native|unknown.
    `jvm` is a Gradle project with no sign of Android: a Kotlin or Java server or library.
    A mobile marker wins over a generic one (a React Native app has a
    package.json; it is never `web`, M3)."""
    folder = Path(folder)
    pkg = _read_json(folder / "package.json")
    pkg = pkg if isinstance(pkg, dict) else None
    if pkg is not None and _deps(pkg) & set(RN_DEPS):
        return "react-native"
    if (folder / "pubspec.yaml").is_file():
        return "flutter" if _is_flutter(folder) else "dart"
    if (folder / "Package.swift").is_file() or _dir_markers(folder):
        return "swift"
    if any((folder / m).is_file() for m in GRADLE_MARKERS):
        return "android" if _is_android(folder) else "jvm"
    if (folder / "go.mod").is_file():
        return "go"
    if (folder / "Cargo.toml").is_file():
        return "rust"
    if (folder / "pyproject.toml").is_file():
        return "python"
    if pkg is not None:
        return "web" if _deps(pkg) & set(WEB_DEPS) else "node"
    if _existing(folder, ["setup.py", "requirements*.txt"]):
        return "python"
    return "unknown"


def slug(part_root: str) -> str:
    """Folder name of a custom stack under .cook/stacks/: `/` -> `-`, root -> `root`."""
    r = part_root.strip("/")
    return "root" if r in ("", ".") else r.replace("/", "-")


def stack_name(part_root: str) -> str:
    s = re.sub(r"[^a-z0-9-]+", "-", slug(part_root).lower()).strip("-")
    return f"custom-{s or 'part'}"


def _rel(repo: Path, path: Path) -> str:
    try:
        return path.relative_to(repo).as_posix()
    except ValueError:
        return path.as_posix()


# --------------------------------------------------------------------------
# find_parts (F3, mobile in v1.9.0)


def _rust_members(repo: Path) -> list[str]:
    try:
        import cook_layer  # noqa: PLC0415
    except ImportError:
        return []
    return cook_layer.rust_members(repo)


def find_parts(repo: Path) -> list[dict]:
    """The folders of `repo` that are their own project: the root, each
    top-level folder and each folder in apps/, packages/, services/ that holds
    a project file (setup.py / requirements*.txt count only at the root;
    `*.xcodeproj` / `*.xcworkspace` folders count too). Each part has a `kind`.
    Dropped: a workspace root when a part sits under it (a Cargo workspace root
    stays instead, and its crates are dropped: its commands check them all); the ios/ and android/
    folders of a React Native or Flutter app (OWNED_DIRS); Gradle modules under
    a folder with settings.gradle. No project file anywhere -> one root part
    with no markers."""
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
            found.append({"root": root, "markers": marks, "workspaceRoot": _is_workspace_root(f),
                          "kind": part_kind(f)})

    def under(child: str, parent: str) -> bool:
        return child != parent and (parent == "." or child.startswith(parent + "/"))

    def child_of(child: str, parent: str) -> str | None:
        """`child`'s folder name when it sits directly in `parent`."""
        if not under(child, parent):
            return None
        rest = child if parent == "." else child[len(parent) + 1:]
        return rest if "/" not in rest else None

    def owned(p: dict) -> bool:
        for q in found:
            name = child_of(p["root"], q["root"])
            if name is None and not (q["root"] == "." and p["markers"] == ["Cargo.toml"]):
                continue
            if name in OWNED_DIRS.get(q["kind"], ()):
                return True
            if (q["root"] == "." and p["markers"] == ["Cargo.toml"]
                    and "workspace" in _read_toml(repo / "Cargo.toml") and p["root"] in _rust_members(repo)):
                return True   # v1.24.0: a crate of the root workspace; the root's commands check it
            if (q["kind"] in ("android", "jvm") and any(m.startswith("settings.gradle") for m in q["markers"])
                    and set(p["markers"]) <= set(GRADLE_MARKERS)):
                return True
        return False

    found = [p for p in found if not owned(p)]
    parts = [p for p in found
             if not (p["workspaceRoot"] and p["kind"] != "rust" and any(under(q["root"], p["root"]) for q in found))]
    if not parts:
        return [{"root": ".", "markers": [], "workspaceRoot": _is_workspace_root(repo), "kind": "unknown"}]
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


MAKEFILES = ("GNUmakefile", "makefile", "Makefile")
RX_MAKE_RULE = re.compile(r"^([A-Za-z0-9_][\w.\- ]*?)\s*::?(?!=)")


def makefile_targets(folder: Path) -> tuple[str, set[str]] | None:
    path = _first_file(folder, MAKEFILES)
    if not path:
        return None
    targets: set[str] = set()
    for ln in path.read_text(encoding="utf-8", errors="replace").splitlines():
        if ln.startswith(("\t", " ", "#", ".")):
            continue
        m = RX_MAKE_RULE.match(ln)
        if m:
            targets.update(m.group(1).split())
    return path.name, targets


def makefile_recipe(folder: Path, target: str) -> str:
    """The recipe lines of `target` (to tell a check-only `format` from a fixer)."""
    path = _first_file(folder, MAKEFILES)
    if not path:
        return ""
    out, inside = [], False
    for ln in _read_text(path).splitlines():
        if ln.startswith("\t"):
            if inside:
                out.append(ln.strip())
            continue
        m = RX_MAKE_RULE.match(ln)
        inside = bool(m and target in m.group(1).split())
    return "\n".join(out)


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
    runners = []   # (runner, label, targets, command_of)
    found = makefile_targets(folder)
    if found:
        runners.append(("make", found[0], found[1], lambda t: makefile_recipe(folder, t)))
    found = taskfile_targets(folder)
    if found:
        runners.append(("task", found[0], found[1], lambda t: ""))  # command not read: bare format skipped
    pkg = _read_json(folder / "package.json")
    scripts = pkg.get("scripts") if isinstance(pkg, dict) else None
    if isinstance(scripts, dict):
        names = {k for k, v in scripts.items() if isinstance(v, str) and v.strip()
                 and not (k == "test" and PLACEHOLDER_TEST.search(v))}
        runners.append((f"{package_manager(repo, folder)} run", "package.json", names,
                        lambda t: str(scripts.get(t) or "")))
    rows = []
    for slot, wanted in TASK_TARGETS.items():
        for runner, label, targets, command_of in runners:
            for t in wanted:
                if t not in targets:
                    continue
                if t in NEEDS_CHECK_FORM and not CHECK_ONLY.search(command_of(t)):
                    continue  # a bare `format` that rewrites files is never a check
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


def _rust_edition(folder: Path) -> str:
    """The edition rustfmt must be told (alone, it never reads Cargo.toml).
    `edition.workspace = true` is looked up in the workspace above. A package
    with no edition is 2015, as in Cargo. A workspace root with no package has
    no edition of its own: 2021."""
    def valid(v) -> bool:
        return isinstance(v, str) and bool(re.fullmatch(r"\d{4}", v))

    def shared(toml: dict):
        return ((toml.get("workspace") or {}).get("package") or {}).get("edition")

    toml = _read_toml(folder / "Cargo.toml")
    if "package" not in toml:
        return shared(toml) if valid(shared(toml)) else "2021"
    edition = toml["package"].get("edition", "2015")
    if isinstance(edition, dict):
        for d in (folder, *folder.resolve().parents):
            up = _read_toml(d / "Cargo.toml")
            if "workspace" in up:
                edition = shared(up)
                break
            if (d / ".git").exists():
                break
    return edition if valid(edition) else "2021"


def _rust_rows(folder: Path) -> list[Candidate]:
    cargo = folder / "Cargo.toml"
    if not cargo.is_file():
        return []
    edition = _rust_edition(folder)
    fmt_conf = _existing(folder, ["rustfmt.toml", ".rustfmt.toml"])
    clippy_conf = _existing(folder, ["clippy.toml", ".clippy.toml"])
    return [
        Candidate("typecheck", "cargo check", "Cargo.toml"),
        Candidate("lint", "cargo clippy -- -D warnings", "Cargo.toml", protects=clippy_conf),
        Candidate("lint", "cargo fmt --check", "Cargo.toml", protects=fmt_conf),
        Candidate("lintFile", RUSTFMT_FILE.replace("{edition}", edition), "Cargo.toml",
                  globs=GLOBS["rust"], protects=fmt_conf),
        Candidate("test", "cargo test", "Cargo.toml"),
    ]


def _checks_vue_files(folder: Path) -> bool:
    """True when the part has .vue files its own tools can read: ESLint needs a Vue
    parser, or it reports every component as a syntax error."""
    pkg = _read_json(folder / "package.json")
    deps = _deps(pkg) if isinstance(pkg, dict) else set()
    if not deps & {"vue", "nuxt"}:
        return False
    return "eslint" not in deps or any(d in VUE_ESLINT for d in deps)


def _node_rows(folder: Path) -> list[Candidate]:
    pkg = _read_json(folder / "package.json")
    if not isinstance(pkg, dict):
        return []
    deps = _deps(pkg)
    lang = "typescript" if ("typescript" in deps or (folder / "tsconfig.json").is_file()) else "javascript"
    rows = []
    if "vue-tsc" in deps and (folder / "tsconfig.json").is_file():
        # Plain tsc cannot read .vue files. A tsconfig that only lists references
        # checks nothing without --build.
        refs = re.search(r'"references"\s*:\s*\[\s*\{', _read_text(folder / "tsconfig.json"))
        rows.append(Candidate("typecheck", "vue-tsc --build" if refs else "vue-tsc --noEmit", "package.json:vue-tsc",
                              protects=_existing(folder, ["tsconfig*.json"])))
    elif "typescript" in deps and (folder / "tsconfig.json").is_file():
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
    if not mypy_files and re.search(r"(?m)^\[mypy\]", _read_text(folder / "setup.cfg")):
        mypy_files = ["setup.cfg"]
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


def _dart_rows(folder: Path) -> list[Candidate]:
    """flutter/dart: analyze is type check + lint in one (the `lint` slot); the
    per-edit check is `dart analyze <file>`; tests never run in hooks."""
    if not (folder / "pubspec.yaml").is_file():
        return []
    flutter = _is_flutter(folder)
    conf = _existing(folder, ["analysis_options.yaml"])
    label = conf[0] if conf else "pubspec.yaml"
    rows = [Candidate("lint", "flutter analyze", label, protects=conf)] if flutter else []
    rows += [
        Candidate("lint", "dart analyze", label, protects=conf),
        Candidate("lintFile", "dart analyze {file}", label, globs=GLOBS["dart"], protects=conf),
        Candidate("format", DART_FORMAT, "pubspec.yaml"),
    ]
    if (folder / "test").is_dir():
        rows.append(Candidate("test", "flutter test" if flutter else "dart test", "pubspec.yaml"))
    return rows


def _swift_rows(folder: Path) -> list[Candidate]:
    """SwiftPM: `swift build` (end of turn only). Xcode-only: no type check in
    hooks (M1; `xcodebuild build` is only offered, see detect `offered`).
    SwiftLint / swift-format only when the project has their config."""
    spm = (folder / "Package.swift").is_file()
    if not spm and not _dir_markers(folder):
        return []
    rows = [Candidate("typecheck", "swift build", "Package.swift")] if spm else []
    lint_conf = _existing(folder, [".swiftlint.yml", ".swiftlint.yaml"])
    if lint_conf:
        rows += [Candidate("lint", "swiftlint lint --quiet", lint_conf[0], protects=lint_conf),
                 Candidate("lintFile", "swiftlint lint --quiet {file}", lint_conf[0], globs=GLOBS["swift"],
                           protects=lint_conf)]
    fmt_conf = _existing(folder, [".swift-format"])
    if fmt_conf:
        rows.append(Candidate("format", SWIFT_FORMAT, fmt_conf[0], protects=fmt_conf))
    if spm and (folder / "Tests").is_dir():
        rows.append(Candidate("test", "swift test", "Package.swift"))
    return rows


def _gradle_text(folder: Path) -> str:
    """Root and module build files (ktlint / detekt are often set up per module)."""
    texts = [_read_text(folder / m) for m in GRADLE_MARKERS]
    for d in _visible_dirs(folder):
        texts += [_read_text(d / m) for m in ("build.gradle", "build.gradle.kts")]
    return "\n".join(texts)


RX_ANDROID = re.compile(r"com\.android\.(?:application|library|dynamic-feature|test|kotlin|tools\.build:gradle)\b"
                        r"|\blibs\.plugins\.android\b|(?m:^\s*android\s*\{)")


def _is_android(folder: Path) -> bool:
    """The Android Gradle plugin in a build file or the version catalog, or an
    Android manifest in the folder or one of its modules."""
    if RX_ANDROID.search(_gradle_text(folder) + "\n" + _read_text(folder / "gradle" / "libs.versions.toml")):
        return True
    return any((d / m).is_file() for d in (folder, *_visible_dirs(folder))
               for m in ("AndroidManifest.xml", "src/main/AndroidManifest.xml"))


def uses_kotlin(folder: Path) -> bool:
    """A Gradle project that has Kotlin code, or whose build applies Kotlin (a new,
    empty project). A Java project with .kts build files is not one."""
    if RX_KOTLIN_BUILD.search(_gradle_text(folder) + "\n" + _read_text(folder / "gradle" / "libs.versions.toml")):
        return True
    return next(kotlin_sources(folder), None) is not None


RX_KOTLIN_BUILD = re.compile(r"org\.jetbrains\.kotlin|\bkotlin\(\s*[\"'](?:jvm|android|multiplatform)|plugins\.kotlin\b|kotlin-gradle-plugin")


def kotlin_sources(folder: Path):
    for d, dirs, files in os.walk(folder):
        dirs[:] = [x for x in dirs if x not in ("build", "node_modules", "buildSrc") and not x.startswith(".")]
        yield from (Path(d) / f for f in files if f.endswith(".kt"))


def gradle_tasks(folder: Path) -> tuple[str, list[str], list[str]]:
    """(compile task or "", check tasks, test tasks) a Gradle project's build files point to. A
    task can still be missing (a plugin applied to one module only): the proof run decides."""
    text = _gradle_text(folder)
    android = _is_android(folder)
    kmp = "multiplatform" in text
    checks = ["lint"] if android else []
    for word, task in (("ktlint", "ktlintCheck"), ("ktfmt.gradle", "ktfmtCheck"), ("spotless", "spotlessCheck"),
                       ("detekt", "detektMain")):   # plain `detekt` skips every rule that needs types
        if word in text and not (word == "ktlint" and "spotless" in text):   # Spotless runs ktlint itself
            if word == "detekt" and kmp:   # the task name changed in detekt 2
                task = "detektMainJvm" if "dev.detekt" in text else "detektJvmMain"
            checks.append(task)
    return ("" if android else "jvmTestClasses" if kmp else "testClasses"), checks, ["allTests" if kmp else "test"]


def _gradle_rows(folder: Path) -> list[Candidate]:
    """Android: `lint`. Other Gradle projects: compile main and test code
    (`lint` is an Android task they don't have). Then ktlint / detekt only when
    set up (M2). End of turn only: Gradle is too slow for a per-edit check, so
    never a lintFile."""
    builds = _existing(folder, GRADLE_MARKERS)
    if not builds:
        return []
    g = "./gradlew" if (folder / "gradlew").is_file() else "gradle"
    text = _gradle_text(folder)
    lint_xml = _existing(folder, ["lint.xml"])
    if _is_android(folder):
        rows = [Candidate("lint", f"{g} lint", builds[0], protects=lint_xml)]
    else:
        rows = [Candidate("typecheck", f"{g} testClasses", builds[0])]
    if "ktlint" in text:
        rows.append(Candidate("lint", f"{g} ktlintCheck", builds[0]))
    detekt_conf = [p for p in ("detekt.yml", "config/detekt/detekt.yml") if (folder / p).is_file()]
    if "detekt" in text or detekt_conf:
        for task in ("detektMain", "detekt"):   # detektMain also runs the rules that need types
            rows.append(Candidate("lint", f"{g} {task}", detekt_conf[0] if detekt_conf else builds[0],
                                  protects=detekt_conf))
    rows.append(Candidate("test", f"{g} test", builds[0]))
    return rows


# Toolchain defaults implied by the project files, tried after the task runners.
# One function per ecosystem; a new ecosystem is a new row.
ROWS = (_go_rows, _rust_rows, _node_rows, _python_rows, _dart_rows, _swift_rows, _gradle_rows)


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
    if (folder / "pubspec.yaml").is_file():
        langs.append("dart")
    if (folder / "Package.swift").is_file() or _dir_markers(folder):
        langs.append("swift")
    builds = _existing(folder, GRADLE_MARKERS)
    if builds:
        kotlin = any(b.endswith(".kts") for b in builds) or "kotlin" in _gradle_text(folder)
        langs += ["kotlin", "java"] if kotlin else ["java"]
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


def _xcode_offer(folder: Path) -> list[dict]:
    """M1: an Xcode-only part has no fast type check. `xcodebuild build` is
    offered as an OFF row the user can switch on; it is never proved here."""
    if (folder / "Package.swift").is_file():
        return []
    marks = _dir_markers(folder)
    if not marks:
        return []
    ws = [m for m in marks if m.endswith(".xcworkspace")]
    proj = [m for m in marks if m.endswith(".xcodeproj")]
    container = f"-workspace {shlex.quote(ws[0])}" if ws else f"-project {shlex.quote(proj[0])}"
    schemes = sorted(p.stem for m in marks for p in (folder / m).glob("xcshareddata/xcschemes/*.xcscheme"))
    scheme = schemes[0] if schemes else Path(proj[0] if proj else ws[0]).stem
    return [{"slot": "typecheck", "command": f"xcodebuild build -quiet {container} -scheme {shlex.quote(scheme)}",
             "default": "off", "available": False,
             "reason": "xcodebuild takes minutes and needs a scheme, so it is off; switch it on to "
                       "type-check at the end of each turn"}]


def detect(repo: Path, part_root: str) -> dict:
    """Candidate custom stack for `part_root` (no proof, no repoId yet).
    `commands` holds the first candidate per slot; `candidates` all of them in
    priority order (task runners first, then toolchain defaults). `kind` is the
    part kind; `offered` (Xcode only) lists commands shown as OFF, never proved."""
    folder = Path(repo) / part_root
    langs, rows = _collect(Path(repo), part_root)
    candidates = {s: [c.command for c in rows if c.slot == s] for s in SLOTS}
    candidates = {s: v for s, v in candidates.items() if v}
    globs: list[str] = []
    for lang in langs:
        globs += [g for g in GLOBS[lang] if g not in globs]
    if _checks_vue_files(folder):
        globs.append("**/*.vue")
    protects: list[str] = []
    for c in rows:
        protects += [p for p in c.protects if p not in protects]
    out = {
        "name": stack_name(part_root),
        "version": "1",
        "source": "custom",
        "partRoot": part_root,
        "language": langs[0] if langs else "unknown",
        "kind": part_kind(folder),
        "detectedFrom": list(dict.fromkeys(c.source for c in rows)),
        "commands": {s: v[0] for s, v in candidates.items()},
        "fileGlobs": globs,
        "protectedFiles": protects,
        "candidates": candidates,
    }
    offered = _xcode_offer(folder)
    if offered:
        out["offered"] = offered
    return out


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
    command), no module download, no go.mod/go.sum rewrite. Rust neither: no
    toolchain and no crate download (v1.24.0). Gradle runs
    --offline and flutter analyze --no-pub (PROOF_REWRITES).
    R8: tool caches that land in the project by default go to `scratch`
    (a temp folder deleted after proof)."""
    env = tool_env(repo, folder)
    env["GOTOOLCHAIN"] = "local"
    env["GOPROXY"] = "off"
    # A vendor/ folder makes Go default to -mod=vendor (offline already); leave it.
    if not (folder / "vendor" / "modules.txt").is_file():
        flags = [f for f in env.get("GOFLAGS", "").split() if not f.startswith("-mod=")]
        env["GOFLAGS"] = " ".join(flags + ["-mod=readonly"])
    env["RUSTUP_AUTO_INSTALL"] = "0"   # v1.24.0: no Rust toolchain download either
    env["CARGO_NET_OFFLINE"] = "true"
    env["CARGO_TARGET_DIR"] = str(scratch / "cargo-target")
    env["MYPY_CACHE_DIR"] = str(scratch / "mypy-cache")
    env["RUFF_CACHE_DIR"] = str(scratch / "ruff-cache")
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    env["FLUTTER_SUPPRESS_ANALYTICS"] = "true"
    return env


def proof_command(cmd: str) -> str:
    """The form of `cmd` a proof run uses (offline Gradle, no `pub get`)."""
    for rx, repl in PROOF_REWRITES:
        cmd = rx.sub(repl, cmd, count=1)
    return cmd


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
    (re.compile(r"(?m)^\s*(?:note|Caused by|help|As a reminder).*offline|but --offline was specified|retry without `--offline`"),
     "needs crates that are not downloaded yet"),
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
    (re.compile(r"toolchain '([^']+)' is not installed"), "Rust toolchain not installed: {0}"),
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
    # v1.9.0 mobile tools
    (re.compile(r"Could not find a file named \"pubspec\.yaml\""), "no pubspec.yaml for this folder"),
    (re.compile(r"No supported devices connected|Flutter SDK not (?:found|available)"),
     "Flutter SDK not available"),
    (re.compile(r"Could not find Package\.swift|error: root manifest not found"),
     "no Package.swift for this folder"),
    (re.compile(r"No lintable files found"), "SwiftLint found no Swift files"),
    (re.compile(r"Could not read configuration|Invalid configuration"), "SwiftLint config could not be loaded"),
    (re.compile(r"Task '([\w:-]+)' not found in (?:root )?project"), "Gradle has no task {0}"),
    (re.compile(r"No cached version of .* available for offline mode"),
     "Gradle dependencies are not downloaded yet (build once, then set up again)"),
    (re.compile(r"Plugin \[id: '([^']+)'[^\n]* was not found in any of the following sources"),
     "Gradle plugin {0} is not downloaded yet (build once, then set up again)"),
    # The build script itself failed, so no code was checked.
    (re.compile(r"\* Where:\s*\n(?:Build|Settings|Initialization) file '(?:[^'\n]*/)?([^'/\n]+)'"), "{0} does not load in Gradle"),
    (re.compile(r"(?:Cannot find a Java installation|No matching toolchains?)[^\n]*languageVersion=(\d+)"),
     "the build asks for Java {0}, which is not installed"),
    (re.compile(r"SDK location not found"), "the Android SDK was not found (set ANDROID_HOME, or sdk.dir in local.properties)"),
    (re.compile(r"No connection to gradle server|Could not (?:resolve|download) .*(?:offline|No cached version)"),
     "Gradle dependencies are not downloaded yet (build once, then set up again)"),
    (re.compile(r"(?m)^ERROR: JAVA_HOME|Unable to locate a Java Runtime"), "no Java runtime for Gradle"),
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


def _hook():
    """cook_hook (same folder): its parsers are the single source of truth."""
    here = str(Path(__file__).resolve().parent)
    if here not in sys.path:
        sys.path.insert(0, here)
    import cook_hook  # noqa: PLC0415
    return cook_hook


def count_issues(output: str, command: str | None = None) -> dict:
    """{"total": n, "byRule": {rule: n}} for one check's output, read with the
    hook's own parser (cook_hook.parse / diag_key), so the count matches what
    the hook would report. Findings without a readable rule id count in
    `total` only. Findings inside node_modules / .venv are not counted."""
    hook = _hook()
    text = hook.strip_ansi(output)
    diags, _ = hook.parse(text)
    if command and "gofmt" in command:
        diags += hook.gofmt_diags(text, "error")
    diags = [d for d in diags if not hook._vendored(d[1])]
    by: dict[str, int] = {}
    for _, t in diags:
        k = hook.diag_key(t)
        if k:
            by[k[3]] = by.get(k[3], 0) + 1
    return {"total": len(diags), "byRule": dict(sorted(by.items(), key=lambda kv: (-kv[1], kv[0])))}


def _issues_of(verdict: str, output: str, command: str) -> dict | None:
    """count_issues for a proof run, tagged `source: "proof"`. None (no count,
    shown as unknown) when the run had findings the parser cannot read: never
    a misleading 0."""
    c = count_issues(output, command)
    if verdict == "findings" and c["total"] == 0:
        return None
    return {**c, "source": "proof"}


def _check(real: str, folder: Path, env: dict, timeout: int, cache: dict) -> tuple[str, str | None, str]:
    """(verdict, reason, output) for one proof run; each real command runs once."""
    if real not in cache:
        res = run(proof_command(real), folder, env, timeout)
        cache[real] = (*classify(res, timeout), res.output)
    return cache[real]


def prove(repo: Path, manifest: dict, timeout: int = PROOF_TIMEOUT) -> dict:
    """Run each candidate once (cwd = part root) and keep the first usable one
    per slot. Returns the final manifest with `proof`, `dropped` and `issues`
    ({slot: {"total", "byRule", "source": "proof"}} for typecheck / lint /
    format; a slot whose findings could not be read has no entry), or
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
    cache: dict[str, tuple[str, str | None, str]] = {}
    commands: dict[str, str] = {}
    proof: dict[str, str] = {}
    issues: dict[str, dict] = {}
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
            verdict, reason, output = _check(real, folder, env, timeout, cache)
            if verdict == "dropped":
                dropped.append({"slot": slot, "command": cmd, "reason": reason})
                continue
            commands[slot], proof[slot] = cmd, verdict
            counted = _issues_of(verdict, output, cmd) if slot in COUNT_SLOTS else None
            if counted is not None:
                issues[slot] = counted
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
    out = {k: v for k, v in manifest.items() if k not in ("candidates", "proof", "dropped", "issues")}
    out["commands"] = commands
    out["proof"] = proof
    out["dropped"] = dropped
    out["issues"] = issues
    out["protectedFiles"] = protects
    if lint_globs:  # lintFile only understands its own file types
        out["fileGlobs"] = lint_globs
    if not out.get("fileGlobs"):
        out["fileGlobs"] = ["**/*"]
    return out


def prove_other(repo: Path, part_root: str, command: str, file_command: str | None = None,
                slot: str = "lint", timeout: int = PROOF_TIMEOUT, globs: list[str] | None = None) -> dict:
    """Prove a command the user typed for "Other" (D7.1-2). `command` runs on
    the whole part (once, like prove); `file_command` must hold `{file}` and is
    tried on one real file (same sample-file rules as prove; `globs` default to
    the part's detected file types). A slot of `test` is never run.

    Returns {"slot", "command", "lintFile", "proof", "dropped", "issues",
    "fileGlobs", "leftovers", "ok"}: a command that fails its proof is None and
    listed in `dropped` with the reason; `ok` is False when nothing survived."""
    repo = Path(repo)
    folder = repo / part_root
    if globs is None:
        globs = detect(repo, part_root)["fileGlobs"] or ["**/*"]
    out: dict = {"slot": slot, "command": None, "lintFile": None, "proof": {}, "dropped": [], "issues": {},
                 "fileGlobs": list(globs)}
    scratch = Path(tempfile.mkdtemp(prefix="cook-proof-"))
    before = _snapshot(folder)
    try:
        env = proof_env(repo, folder, scratch)
        cache: dict = {}
        if not (command or "").strip():
            out["dropped"].append({"slot": slot, "command": command or "", "reason": "no command given"})
        elif slot == "test":
            out["command"], out["proof"]["test"] = command, "not-run"
        else:
            verdict, reason, output = _check(command, folder, env, timeout, cache)
            if verdict == "dropped":
                out["dropped"].append({"slot": slot, "command": command, "reason": reason})
            else:
                out["command"], out["proof"][slot] = command, verdict
                counted = _issues_of(verdict, output, command)
                if counted is not None:
                    out["issues"][slot] = counted
        if file_command:
            target = sample_file(folder, globs) if "{file}" in file_command else None
            if "{file}" not in file_command:
                reason = "the per-file command needs {file} where the file name goes"
            elif not target:
                reason = "no matching file to try it on"
            else:
                verdict, reason, _ = _check(file_command.replace("{file}", shlex.quote(target)),
                                            folder, env, timeout, cache)
                if verdict != "dropped":
                    out["lintFile"], out["proof"]["lintFile"] = file_command, verdict
                    reason = None
            if reason:
                out["dropped"].append({"slot": "lintFile", "command": file_command, "reason": reason})
    finally:
        shutil.rmtree(scratch, ignore_errors=True)
    out["leftovers"] = sorted(_snapshot(folder) - before)
    out["ok"] = out["command"] is not None or out["lintFile"] is not None
    return out


# --------------------------------------------------------------------------
# read_harness: what the user already runs (pure reads, no commands)


# Claude Code hook job, by the first matching keyword row (data, not code).
# PreToolUse hooks are guards whatever they run.
HOOK_JOBS = (
    ("format", re.compile(r"prettier|ruff format|\bblack\b|dart format|swift[- ]format|gofmt|rustfmt|"
                          r"cargo fmt|biome format|\bisort\b")),
    ("typecheck", re.compile(r"\btsc\b|mypy|pyright|\bty check|swift build|cargo check|go build|xcodebuild")),
    ("lint", re.compile(r"eslint|ruff|biome|oxlint|swiftlint|golangci|clippy|go vet|(?:dart|flutter) analyze|"
                        r"ktlint|detekt|\blint\b")),
    ("test", re.compile(r"pytest|vitest|jest|go test|cargo test|swift test|(?:flutter|dart) test|\btest\b")),
)
GUARD_EVENTS = ("PreToolUse",)

# Tool names read out of commit and CI commands, as (label, pattern).
RUN_TOOLS = (
    ("ruff", r"ruff"), ("eslint", r"eslint"), ("prettier", r"prettier"), ("biome", r"biome"),
    ("oxlint", r"oxlint"), ("mypy", r"mypy"), ("pyright", r"pyright"), ("ty", r"ty check"),
    ("tsc", r"tsc"), ("pytest", r"pytest"), ("vitest", r"vitest"), ("jest", r"jest"), ("black", r"black"),
    ("isort", r"isort"), ("swiftlint", r"swiftlint"), ("swift-format", r"swift[- ]format"),
    ("swift build", r"swift build"), ("swift test", r"swift test"), ("dart analyze", r"dart analyze"),
    ("dart format", r"dart format"), ("dart test", r"dart test"), ("flutter analyze", r"flutter analyze"),
    ("flutter test", r"flutter test"), ("golangci-lint", r"golangci-lint"), ("gofmt", r"gofmt"),
    ("go vet", r"go vet"), ("go test", r"go test"), ("go build", r"go build"), ("clippy", r"clippy"),
    ("rustfmt", r"rustfmt|cargo fmt"), ("cargo test", r"cargo test"), ("cargo check", r"cargo check"),
    ("ktlint", r"ktlint"), ("detekt", r"detekt"), ("gradle lint", r"(?:gradlew|gradle) [\w: -]*\blint\b"),
    ("lint-staged", r"lint-staged"), ("xcodebuild", r"xcodebuild"),
)
RX_RUN_TOOLS = [(label, re.compile(r"(?<![\w-])(?:" + rx + r")(?![\w-])")) for label, rx in RUN_TOOLS]

INSTRUCTION_FILES = ("CLAUDE.md", "CLAUDE.local.md", "AGENTS.md")
HUSKY_HOOKS = ("pre-commit", "pre-push", "commit-msg", "pre-merge-commit")
LEFTHOOK_FILES = ("lefthook.yml", "lefthook.yaml", ".lefthook.yml", ".lefthook.yaml",
                  "lefthook-local.yml", "lefthook-local.yaml")


def hook_job(event: str, command: str) -> str:
    if event in GUARD_EVENTS:
        return "guard"
    for job, rx in HOOK_JOBS:
        if rx.search(command):
            return job
    return "other"


def tools_in(text: str) -> list[str]:
    """Known tool names in a block of shell commands, in the order they appear."""
    hits: list[tuple[int, str]] = []
    for label, rx in RX_RUN_TOOLS:
        m = rx.search(text)
        if m:
            hits.append((m.start(), label))
    return list(dict.fromkeys(label for _, label in sorted(hits)))


def _no_comments(text: str) -> str:
    return "\n".join(ln for ln in text.splitlines() if not ln.lstrip().startswith("#"))


def _claude_hooks(repo: Path) -> list[dict]:
    out = []
    for name in ("settings.json", "settings.local.json"):
        data = _read_json(repo / ".claude" / name)
        hooks = data.get("hooks") if isinstance(data, dict) else None
        if not isinstance(hooks, dict):
            continue
        for event, groups in hooks.items():
            for group in groups if isinstance(groups, list) else []:
                if not isinstance(group, dict):
                    continue
                for h in group.get("hooks") or []:
                    cmd = h.get("command") if isinstance(h, dict) else None
                    if not isinstance(cmd, str) or not cmd.strip() or "cook_hook.py" in cmd:
                        continue  # cook's own entries are not the user's harness
                    out.append({"event": event, "command": cmd, "matcher": group.get("matcher"),
                                "source": f".claude/{name}", "job": hook_job(event, cmd)})
    return out


def _formatter_at(base: Path) -> tuple[str, str] | None:
    """(tool, file) for the formatter configured in `base`, or None."""
    pkg = _read_json(base / "package.json")
    prettier = _existing(base, [".prettierrc", ".prettierrc.*", "prettier.config.*"])
    if prettier:
        return "prettier", prettier[0]
    if isinstance(pkg, dict) and "prettier" in pkg:
        return "prettier", "package.json:prettier"
    biome = _existing(base, ["biome.json", "biome.jsonc"])
    if biome:
        conf = _read_json(base / biome[0])
        fmt = conf.get("formatter") if isinstance(conf, dict) else None
        if not (isinstance(fmt, dict) and fmt.get("enabled") is False):
            return "biome", biome[0]
    tool = _read_toml(base / "pyproject.toml").get("tool") or {}
    ruff = tool.get("ruff") if isinstance(tool, dict) else None
    if isinstance(ruff, dict) and "format" in ruff:
        return "ruff format", "pyproject.toml:tool.ruff.format"
    for f in _existing(base, ["ruff.toml", ".ruff.toml"]):
        if "format" in _read_toml(base / f):
            return "ruff format", f
    if isinstance(tool, dict) and "black" in tool:
        return "black", "pyproject.toml:tool.black"
    if (base / ".swift-format").is_file():
        return "swift-format", ".swift-format"
    if re.search(r"(?m)^formatter:", _read_text(base / "analysis_options.yaml")):
        return "dart format", "analysis_options.yaml:formatter"
    return None


def _commit_checks(repo: Path, base: Path) -> list[dict]:
    out = []
    pc = base / ".pre-commit-config.yaml"
    if pc.is_file():
        ids = re.findall(r"(?m)^\s*-\s*id:\s*['\"]?([\w.-]+)", _read_text(pc))
        out.append({"tool": "pre-commit", "runs": list(dict.fromkeys(ids)), "source": _rel(repo, pc)})
    husky = base / ".husky"
    for name in HUSKY_HOOKS:
        f = husky / name
        if f.is_file():
            out.append({"tool": "husky", "runs": tools_in(_no_comments(_read_text(f))), "source": _rel(repo, f)})
    for name in LEFTHOOK_FILES:
        f = base / name
        if f.is_file():
            out.append({"tool": "lefthook", "runs": tools_in(_no_comments(_read_text(f))),
                        "source": _rel(repo, f)})
    return out


def workflow_runs(text: str) -> str:
    """The shell text of every `run:` step in a GitHub Actions workflow
    (one-line and block forms)."""
    lines = text.splitlines()
    out: list[str] = []
    i = 0
    while i < len(lines):
        m = re.match(r"^(\s*)(?:-\s+)?run:\s*(.*)$", lines[i])
        i += 1
        if not m:
            continue
        rest = m.group(2).strip()
        if rest and rest[0] not in "|>":
            out.append(rest)
            continue
        indent = len(m.group(1))
        while i < len(lines) and (not lines[i].strip() or len(lines[i]) - len(lines[i].lstrip()) > indent):
            out.append(lines[i].strip())
            i += 1
    return "\n".join(out)


def _ci_checks(repo: Path, base: Path) -> list[dict]:
    wf = base / ".github" / "workflows"
    out = []
    try:
        files = sorted(p for p in wf.iterdir() if p.is_file() and p.suffix in (".yml", ".yaml"))
    except OSError:
        return []
    for f in files:
        runs = tools_in(_no_comments(workflow_runs(_read_text(f))))
        if runs:
            out.append({"workflow": _rel(repo, f), "runs": runs})
    return out


def _instruction_files(repo: Path, base: Path) -> list[str]:
    out = [_rel(repo, base / n) for n in INSTRUCTION_FILES if (base / n).is_file()]
    rules = base / ".claude" / "rules"
    if rules.is_dir():
        out += sorted(_rel(repo, p) for p in rules.rglob("*.md") if p.is_file())
    return out


def read_harness(repo: Path, part_root: str) -> dict:
    """What the user already has, for one part (pure reads, no commands).
    Claude Code settings are read at the repo root; everything else at the
    repo root and the part root. CLAUDE.md / AGENTS.md are listed, never read
    (D3: the agent reads them and passes --prefs). cook's own hook entries
    are left out."""
    repo = Path(repo)
    bases = list(dict.fromkeys([repo, repo / part_root]))
    formatter = {"tool": None, "source": None}
    for base in reversed(bases):   # the part's own config first
        found = _formatter_at(base)
        if found:
            formatter = {"tool": found[0], "source": _rel(repo, base / found[1].split(":")[0])
                         + (":" + found[1].split(":", 1)[1] if ":" in found[1] else "")}
            break
    commit: list[dict] = []
    ci: list[dict] = []
    instr: list[str] = []
    for base in bases:
        commit += _commit_checks(repo, base)
        ci += _ci_checks(repo, base)
        instr += _instruction_files(repo, base)
    return {
        "claudeHooks": _claude_hooks(repo),
        "editorconfig": any((b / ".editorconfig").is_file() for b in bases),
        "formatter": formatter,
        "commitChecks": commit,
        "ciChecks": ci,
        "instructionFiles": list(dict.fromkeys(instr)),
    }


# --------------------------------------------------------------------------
# floor_evidence (D5: evidence on the existing floor rules only)


RX_RULE_ID = re.compile(r"(?m)^id:\s*['\"]?([\w.-]+)")
FLOOR_EVIDENCE_MAX = 3


def find_ast_grep(folder: Path, env: dict | None = None) -> str | None:
    """The part's own ast-grep (node_modules/.bin, .venv/bin), else PATH."""
    for sub in ("node_modules/.bin", ".venv/bin"):
        p = Path(folder) / sub / "ast-grep"
        if p.is_file() and os.access(p, os.X_OK):
            return str(p)
    return shutil.which("ast-grep", path=(env or os.environ).get("PATH"))


def floor_evidence(folder: Path, rules_dir: Path, env: dict | None = None, timeout: int = 60) -> dict:
    """{"floor.<rule-file-stem>": ["path:line", ...]} (at most 3 per rule,
    sorted; [] when the rule finds nothing) from one read-only `ast-grep scan`
    of `folder` with the floor rules in `rules_dir`. No ast-grep ->
    {"_unavailable": reason}; a failed or timed-out scan the same."""
    folder, rules_dir = Path(folder), Path(rules_dir)
    files = sorted(p for p in rules_dir.glob("*.y*ml") if p.suffix in (".yml", ".yaml"))
    stems: dict[str, str] = {}
    for p in files:
        for rid in RX_RULE_ID.findall(_read_text(p)):
            stems[rid] = p.stem
    binary = find_ast_grep(folder, env)
    if not binary:
        return {"_unavailable": "ast-grep not installed; floor evidence shown after install"}
    if not files:
        return {}
    run_env = dict(env) if env else tool_env(folder, folder)
    with tempfile.TemporaryDirectory(prefix="cook-floor-") as tmp:
        cfg = Path(tmp) / "sgconfig.yml"
        cfg.write_text(f"ruleDirs:\n  - {json.dumps(str(rules_dir.resolve()))}\n", encoding="utf-8")
        try:
            p = subprocess.run([binary, "scan", "--json", "-c", str(cfg)], cwd=str(folder), env=run_env,
                               stdin=subprocess.DEVNULL, capture_output=True, timeout=timeout)
        except subprocess.TimeoutExpired:
            return {"_unavailable": f"ast-grep timed out after {timeout}s"}
        except OSError as e:
            return {"_unavailable": f"ast-grep could not start: {e}"}
    try:  # exit 1 = error-severity matches found; anything else is a failed scan
        matches = json.loads(p.stdout.decode("utf-8", "replace")) if p.returncode in (0, 1) else None
    except ValueError:
        matches = None
    if matches is None:
        err = (p.stderr.decode("utf-8", "replace").strip().splitlines() or [f"exit {p.returncode}"])[0]
        return {"_unavailable": f"ast-grep failed: {err[:200]}"}
    hits: dict[str, set[tuple[str, int]]] = {f"floor.{p.stem}": set() for p in files}
    for m in matches if isinstance(matches, list) else []:
        try:
            key = f"floor.{stems.get(m['ruleId'], m['ruleId'])}"
            hits.setdefault(key, set()).add((str(m["file"]), int(m["range"]["start"]["line"]) + 1))
        except (KeyError, TypeError, ValueError):
            continue
    return {k: [f"{f}:{ln}" for f, ln in sorted(v)[:FLOOR_EVIDENCE_MAX]] for k, v in sorted(hits.items())}


def floor_candidates(folder: Path, cand_dir: Path, env: dict | None = None, timeout: int = 60) -> dict:
    """v1.11.0: security rules built from the code. A stack's `floor/candidates/`
    holds rules that stay out of a project until its code shows the risk area:
    `rules/<stem>.yml` is the rule, `when/<stem>.yml` the trigger (id `<stem>-when`,
    usually an import). One read-only ast-grep scan runs both. Returns
    {"floor.<stem>": {"uses": ["path:line"], "hits": ["path:line"]}} for each
    candidate whose trigger or rule matched (max 3 of each), or {"_unavailable": reason}."""
    folder, cand_dir = Path(folder), Path(cand_dir)
    rules = sorted(p for p in (cand_dir / "rules").glob("*.yml"))
    if not rules:
        return {}
    binary = find_ast_grep(folder, env)
    if not binary:
        return {"_unavailable": "ast-grep not installed; rules built from the code shown after install"}
    stems: dict[str, tuple[str, str]] = {}
    for kind in ("rules", "when"):
        for p in sorted((cand_dir / kind).glob("*.yml")):
            for rid in RX_RULE_ID.findall(_read_text(p)):
                stems[rid] = (p.stem, "uses" if kind == "when" else "hits")
    run_env = dict(env) if env else tool_env(folder, folder)
    with tempfile.TemporaryDirectory(prefix="cook-floor-cand-") as tmp:
        cfg = Path(tmp) / "sgconfig.yml"
        dirs = [json.dumps(str((cand_dir / k).resolve())) for k in ("rules", "when") if (cand_dir / k).is_dir()]
        cfg.write_text("ruleDirs:\n" + "".join(f"  - {d}\n" for d in dirs), encoding="utf-8")
        try:
            p = subprocess.run([binary, "scan", "--json", "-c", str(cfg)], cwd=str(folder), env=run_env,
                               stdin=subprocess.DEVNULL, capture_output=True, timeout=timeout)
        except subprocess.TimeoutExpired:
            return {"_unavailable": f"ast-grep timed out after {timeout}s"}
        except OSError as e:
            return {"_unavailable": f"ast-grep could not start: {e}"}
    try:
        matches = json.loads(p.stdout.decode("utf-8", "replace")) if p.returncode in (0, 1) else None
    except ValueError:
        matches = None
    if matches is None:
        err = (p.stderr.decode("utf-8", "replace").strip().splitlines() or [f"exit {p.returncode}"])[0]
        return {"_unavailable": f"ast-grep failed: {err[:200]}"}
    found: dict[str, dict[str, set]] = {}
    for m in matches if isinstance(matches, list) else []:
        try:
            stem, what = stems[m["ruleId"]]
            found.setdefault(f"floor.{stem}", {"uses": set(), "hits": set()})[what].add(
                (str(m["file"]), int(m["range"]["start"]["line"]) + 1))
        except (KeyError, TypeError, ValueError):
            continue
    return {k: {w: [f"{f}:{ln}" for f, ln in sorted(v[w])[:FLOOR_EVIDENCE_MAX]] for w in ("uses", "hits")}
            for k, v in sorted(found.items())}


# --------------------------------------------------------------------------
# kit_suggestions (mobile parts: the shelf kits, read as data)


DART_KIT = "kits/dart/analysis_options.yaml"
SWIFT_TOOLING = "standards/swift/refs/tooling.md"
APPLE_RELEASE_KIT = "kits/apple/verify-release.sh"
XCODE_WARNINGS_SETTING = "SWIFT_WARNINGS_AS_ERRORS_GROUPS"


def md_block(rel: str, heading: str, lang: str | None = None) -> str | None:
    """The first fenced code block (of `lang`, if given) under the heading whose
    title ends with `heading` in the cook file `rel`, without the fences."""
    lines = _read_text(COOK_ROOT / rel).splitlines()
    level = None
    i = 0
    while i < len(lines):
        m = re.match(r"^(#{1,6})\s+(.*?)\s*$", lines[i])
        if m and level is None and m.group(2).lower().endswith(heading.lower()):
            level = len(m.group(1))
        elif m and level is not None and len(m.group(1)) <= level:
            return None
        elif level is not None and lines[i].startswith("```"):
            tag = lines[i][3:].strip()
            body = []
            i += 1
            while i < len(lines) and not lines[i].startswith("```"):
                body.append(lines[i])
                i += 1
            if lang is None or tag == lang:
                return "\n".join(body) + "\n"
        i += 1
    return None


def _kit(kit: str, piece: str, default: str, why: str, files=(), layer=None, report=None, **extra) -> dict:
    return {"kit": kit, "piece": piece, "default": default, "files": list(files), "layer": layer,
            "why": why, "reportLine": report, **extra}


def _dart_kit(folder: Path, flutter: bool) -> dict:
    text = _read_text(COOK_ROOT / DART_KIT)
    content = None
    pkg = "lints"
    if flutter:
        m = re.search(r"(package:(flutter_lints)/[\w/.-]+\.yaml)", text)
        if m:
            pkg = m.group(2)
            content = re.sub(r"(?m)^include:.*$", f"include: {m.group(1)}", text, count=1)
    if _existing(folder, ["analysis_options.yaml"]):
        return _kit("dart-analysis-options", "lint", "KEEP",
                    "you already have analysis_options.yaml; cook's kit can sit under it through `include:`",
                    [{"to": ".cook/kits/dart/analysis_options.yaml", "from": DART_KIT, "content": content}],
                    layer="include")
    why = "no analysis_options.yaml yet: lints 6 / flutter_lints 6 with strict casts and types"
    if not re.search(rf"(?m)^\s+{pkg}:", _read_text(folder / "pubspec.yaml")):
        why += f"; needs `{pkg}` in dev_dependencies (`dart pub add --dev {pkg}`)"
    return _kit("dart-analysis-options", "lint", "ADD", why,
                [{"to": "analysis_options.yaml", "from": DART_KIT, "content": content}])


def _swiftlint_kit(folder: Path) -> dict:
    block = md_block(SWIFT_TOOLING, "SwiftLint", "yaml")
    if block is None:
        return _kit("swiftlint", "lint", "REPORT", "cook's SwiftLint kit text was not found",
                    report=f"SwiftLint kit: no yaml block under the SwiftLint heading in {SWIFT_TOOLING}")
    if _existing(folder, [".swiftlint.yml", ".swiftlint.yaml"]):
        return _kit("swiftlint", "lint", "KEEP",
                    "you already have .swiftlint.yml; cook's rules can sit under it through `parent_config`",
                    [{"to": ".cook/kits/swift/.swiftlint.yml", "from": SWIFT_TOOLING, "content": block}],
                    layer="parent_config")
    return _kit("swiftlint", "lint", "ADD", "no .swiftlint.yml yet: force-unwrap, unsafe-Sendable and print rules",
                [{"to": ".swiftlint.yml", "from": SWIFT_TOOLING, "content": block}])


def _swift_format_kit(repo: Path, root: str) -> dict:
    folder = repo / root
    if (folder / ".swift-format").is_file():
        return _kit("swift-format", "format", "KEEP", "you already have .swift-format")
    fmt = read_harness(repo, root)["formatter"]
    if fmt["tool"]:
        return _kit("swift-format", "format", "KEEP",
                    f"you already format with {fmt['tool']} ({fmt['source']}); cook never adds a second formatter")
    block = md_block(SWIFT_TOOLING, "swift-format")
    if block is None:
        return _kit("swift-format", "format", "REPORT", "cook has no swift-format config text yet",
                    report=f"swift-format: no config block in {SWIFT_TOOLING} yet; "
                           "`swift format dump-configuration > .swift-format` writes the default one")
    return _kit("swift-format", "format", "ADD", "no formatter set up yet",
                [{"to": ".swift-format", "from": SWIFT_TOOLING, "content": block}])


def _warning_lines() -> list[str]:
    block = md_block(SWIFT_TOOLING, "Compiler settings", "swift") or ""
    return [re.sub(r"\s*//.*$", "", ln).strip() for ln in block.splitlines() if ".treatWarning(" in ln]


def _spm_warnings_kit(folder: Path) -> dict:
    manifest = _read_text(folder / "Package.swift")
    lines = _warning_lines()
    if re.search(r"treatWarning|treatAllWarnings|warnings-as-errors", manifest):
        return _kit("swift-warnings-as-errors", "types", "KEEP", "Package.swift already promotes warnings to errors")
    why = "edits your Package.swift: add to each target's swiftSettings: " + " ".join(lines)
    m = re.search(r"swift-tools-version:\s*([\d.]+)", manifest)
    if m and tuple(int(x) for x in m.group(1).split(".")[:2]) < (6, 2):
        why += f" (needs swift-tools-version 6.2; yours is {m.group(1)})"
    return _kit("swift-warnings-as-errors", "types", "ASK", why, lines=lines)


def _xcode_warnings_kit(folder: Path) -> dict:
    groups = [m.group(1) for ln in _warning_lines() for m in [re.search(r'treatWarning\("(\w+)"', ln)] if m]
    pbx = "".join(_read_text(p) for m in _dir_markers(folder) for p in (folder / m).glob("project.pbxproj"))
    if re.search(rf"{XCODE_WARNINGS_SETTING}|SWIFT_TREAT_WARNINGS_AS_ERRORS = YES", pbx):
        return _kit("xcode-warnings-as-errors", "types", "KEEP", "your Xcode build settings already promote warnings")
    setting = f"{XCODE_WARNINGS_SETTING} = {' '.join(groups)}".rstrip(" =")
    return _kit("xcode-warnings-as-errors", "types", "REPORT", "cook never edits .pbxproj files",
                report=f"Xcode: set {setting} in your target's build settings (cook never edits .pbxproj files)")


def kit_suggestions(repo: Path, part: dict) -> list[dict]:
    """The shelf kits that fit a mobile part (plan "Kit suggestions"), each
    {"kit", "piece", "default": ADD|KEEP|ASK|REPORT|OFF, "files": [{"to",
    "from", "content"}], "layer": include|parent_config|None, "why",
    "reportLine"}. `to` is part-relative; `from` is the cook source file;
    `content` is set when the text differs from that file (extracted from a
    markdown shelf, or adapted for Flutter). Pure reads: nothing is written.
    Other kinds -> []."""
    repo = Path(repo)
    root = part.get("root", ".")
    folder = repo / root
    kind = part.get("kind") or part_kind(folder)
    out: list[dict] = []
    if kind in ("dart", "flutter"):
        out.append(_dart_kit(folder, kind == "flutter"))
    if kind == "swift":
        spm = (folder / "Package.swift").is_file()
        xcode = bool(_dir_markers(folder))
        out.append(_swiftlint_kit(folder))
        out.append(_swift_format_kit(repo, root))
        if spm:
            out.append(_spm_warnings_kit(folder))
        if xcode:
            out.append(_xcode_warnings_kit(folder))
            out.append(_kit("apple-release-check", "release", "OFF",
                            "a release step (codesign, notarytool, stapler), not an edit check; off unless you ask",
                            [{"to": ".cook/kits/apple/verify-release.sh", "from": APPLE_RELEASE_KIT,
                              "content": None}]))
    return out


# --------------------------------------------------------------------------
# CLI (debugging)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Find parts, detect and prove custom stacks.")
    ap.add_argument("mode", choices=("parts", "detect", "prove", "harness", "kits"))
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
    elif args.mode == "harness":
        result = read_harness(repo, args.part)
    elif args.mode == "kits":
        result = kit_suggestions(repo, {"root": args.part})
    else:
        result = prove(repo, detect(repo, args.part), args.timeout)
    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
