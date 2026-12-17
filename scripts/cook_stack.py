#!/usr/bin/env python3
"""cook stack setup (v1.7.0 Phase 1; parts and custom stacks v1.8.0).

Applies a cook stack (`stacks/<name>/stack.json`) to a project, records every
change in `.cook/stack.lock.json`, and can report, update or undo it.

v1.8.0: a repo may have several parts (one folder + one stack each, found by
`cook_detect.find_parts`). A part uses a shipped cook stack when one matches,
else cook builds a custom stack from the tools the folder already uses
(`cook_detect.detect` + `prove`, which runs each command once) and stores it
in `.cook/stacks/<slug>/stack.json`. A part with no usable checks is skipped
and reported. A repo with one part at its root takes the v1.7.0 path
unchanged. Every
command is a dry run unless `--apply` is given; the dry run lists exactly the
changes apply makes. Stdlib only. Layering into existing configs is delegated to
`cook_layer` (Phase 3); hook entries come from `cook_hook.hook_entries()`
(Phase 2), so the hook command text lives in one place.

Usage
-----
  cook_stack.py setup  [--stack NAME] [--part ROOT=STACK|custom|skip ...]
                       [--pm npm|pnpm|yarn|bun] [--apply] [--json]
                       [--no-install] [--project DIR]
  cook_stack.py status [--json] [--project DIR]
  cook_stack.py update [--part ROOT=STACK|custom|skip ...] [--apply] [--json]
                       [--no-install] [--force] [--project DIR]
  cook_stack.py remove [--apply] [--json] [--project DIR]

  --stack       skip detection (needed when the folder is empty or ambiguous);
                only when the repo has one part.
  --part        pick the stack for one part folder (repeat per folder):
                a cook stack name, `custom` (build one from the code) or `skip`.
                On `update`, `--part ROOT=NAME` switches a custom part to a
                cook stack.
  --pm          package manager for web stacks when no lockfile names one
                (several parts: fills only the parts with no lockfile).
  --no-install  plan and apply everything except the package install (tests).
  --force       `update` even when the stack version has not changed.

What setup does (dry run lists it, --apply does it):
  - fresh mode: copies the stack's `files[]` into the project;
    layered mode (existing configs): asks cook_layer for one-line extends;
  - copies the security floor into `.cook/<stack>/floor/` (both modes);
  - appends missing `.gitignore` lines;
  - merges cook's hook entries into `.claude/settings.json`;
  - installs devDependencies + installTools with the project's package manager;
  - backs up every pre-existing file it modifies into `.cook/backup/`;
  - writes `.cook/stack.lock.json`.

Exit codes: 0 ok (also "already set up" and "Heph set this project up"),
1 error, 2 a decision is needed (no or ambiguous stack, unknown package
manager): the options and the flag that answers them are printed.
"""
from __future__ import annotations

import argparse
import copy
import difflib
import fnmatch
import hashlib
import json
import re
import shutil
import subprocess
import sys
import tempfile
import time
import tomllib
from dataclasses import dataclass, field
from types import SimpleNamespace
from datetime import datetime, timezone
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPTS))
STACKS = SCRIPTS.parent / "stacks"

COOK_VERSION = "1.8.0"
LOCK_VERSION = 1
LOCK = ".cook/stack.lock.json"
COOK_DIR = ".cook"
BACKUP = ".cook/backup"
COOK_GITIGNORE = ".cook/.gitignore"
SETTINGS = ".claude/settings.json"
HOOK_MARKER = "cook_hook.py"
LOCK_COMMANDS = ("typecheck", "lint", "lintFile", "floor", "floorFile", "test")
STACKS_REL = ".cook/stacks"   # v1.8.0: custom stacks, one folder per part slug
CUSTOM_SLOTS = ("typecheck", "lint", "lintFile", "test")
CUSTOM_FILE_KEYS = ("name", "version", "source", "repoId", "partRoot", "language", "detectedFrom",
                    "commands", "fileGlobs", "protectedFiles", "proof", "dropped")
PROOF_WORDS = {"passed": "passed", "findings": "ran and found problems (kept: real findings)",
               "not-run": "not run (hooks never run tests)"}

LOCKFILES = {
    "package-lock.json": "npm", "npm-shrinkwrap.json": "npm",
    "pnpm-lock.yaml": "pnpm", "yarn.lock": "yarn",
    "bun.lock": "bun", "bun.lockb": "bun",
}
PM_LOCKFILE = {"npm": "package-lock.json", "pnpm": "pnpm-lock.yaml",
               "yarn": "yarn.lock", "bun": "bun.lock", "uv": "uv.lock"}
ADD_DEV = {"npm": ["npm", "install", "-D"], "pnpm": ["pnpm", "add", "-D"],
           "yarn": ["yarn", "add", "-D"], "bun": ["bun", "add", "-d"]}
WEB_PMS = tuple(ADD_DEV)
# Used only when a stack.json has no `detect` / `fileGlobs` yet (contract fallback).
FALLBACK_DETECT = {
    "web": {"files": ["package.json"], "packageDeps": ["react", "vite", "react-dom"], "weight": 10},
    "python": {"files": ["pyproject.toml", "*.py", "requirements*.txt"], "packageDeps": [], "weight": 10},
}
FALLBACK_GLOBS = {
    "web": ["**/*.ts", "**/*.tsx", "**/*.js", "**/*.jsx", "**/*.mjs", "**/*.cjs"],
    "python": ["**/*.py", "**/*.pyi"],
}
# Packages that belong to the linter cook would add; dropped when the project
# already has a different linter (D2, cook_layer reports lint_skipped).
LINTER_PACKAGE = re.compile(r"eslint|^ruff$")
# Another harness's per-edit lint hook (D2: no duplicate hooks).
OTHER_LINT_HOOK = re.compile(r"\b(eslint|ruff|biome|oxlint|flake8|lint)\b|post-edit")
# How to bring installed packages back in line with a restored lockfile (F2).
# cook prints it after `remove`; it never runs it.
REINSTALL = {"npm": "npm ci", "pnpm": "pnpm install --frozen-lockfile",
             "yarn": "yarn install --frozen-lockfile", "bun": "bun install --frozen-lockfile",
             "uv": "uv sync --locked"}
# P1: a fresh Python project with one src/<pkg>/__init__.py keeps packaging on.
BUILD_SYSTEM = '[build-system]\nrequires = ["uv_build>=0.13,<0.14"]\nbuild-backend = "uv_build"\n\n'


class Decision(Exception):
    """A choice the user must make. Exit 2; lines go to stdout."""

    def __init__(self, *lines: str):
        super().__init__(lines[0] if lines else "")
        self.lines = list(lines)


class CookError(Exception):
    """Exit 1."""


# --------------------------------------------------------------------------
# small helpers


def sha256(path: Path) -> str | None:
    if not path.is_file():
        return None
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read_json(path: Path):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def write_json(path: Path, data) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")


def rel(root: Path, p: Path) -> str:
    return p.relative_to(root).as_posix()


def get(obj, key, default=None):
    """Attribute or key access, so LayerPlan may be a dataclass or a dict."""
    if isinstance(obj, dict):
        return obj.get(key, default)
    return getattr(obj, key, default)


def remove_path(p: Path) -> None:
    if p.is_dir() and not p.is_symlink():
        shutil.rmtree(p)
    elif p.exists() or p.is_symlink():
        p.unlink()


def prune_empty_dirs(root: Path, start: Path) -> None:
    d = start
    while d != root and root in d.parents:
        try:
            d.rmdir()
        except OSError:
            return
        d = d.parent


def load_stacks() -> dict[str, tuple[Path, dict]]:
    out = {}
    for f in sorted(STACKS.glob("*/stack.json")):
        m = json.loads(f.read_text(encoding="utf-8"))
        out[m.get("name", f.parent.name)] = (f.parent, m)
    return out


def is_python(name: str, manifest: dict) -> bool:
    return manifest.get("language") == "python" or name == "python"


def hook_entries() -> dict:
    """Cook's hook entries, from Phase 2's module (one source of truth)."""
    import cook_hook  # noqa: PLC0415
    entries = cook_hook.hook_entries()
    return entries.get("hooks", entries)


def has_marker(group) -> bool:
    """A settings.json matcher group that holds a cook hook (Phase 2's matcher)."""
    import cook_hook  # noqa: PLC0415
    return isinstance(group, dict) and cook_hook.is_cook_entry(group)


def load_layer():
    try:
        import cook_layer  # noqa: PLC0415
    except ImportError:
        return None
    return cook_layer


# --------------------------------------------------------------------------
# detection


def project_deps(root: Path) -> set[str]:
    pkg = read_json(root / "package.json") or {}
    names: set[str] = set()
    for key in ("dependencies", "devDependencies", "peerDependencies", "optionalDependencies"):
        if isinstance(pkg.get(key), dict):
            names |= set(pkg[key])
    return names


def detect_stacks(root: Path, stacks: dict) -> list[str]:
    deps = project_deps(root)
    hits = []
    for name, (_d, m) in stacks.items():
        det = m.get("detect") or FALLBACK_DETECT.get(name)
        if not det:
            continue
        files = det.get("files") or []
        if files and not any(any(root.glob(g)) for g in files):
            continue
        want = det.get("packageDeps") or []
        if want and not deps & set(want):
            continue
        hits.append((-int(det.get("weight", 0)), name))
    return [n for _w, n in sorted(hits)]


def heph_markers(root: Path) -> list[str]:
    """What Heph's `init` writes into a project (heph repo, scripts/init.mjs):
    heph.config.json, the .heph/ folder, and enabledPlugins naming heph."""
    found = [m for m in ("heph.config.json", ".heph") if (root / m).exists()]
    settings = read_json(root / SETTINGS) or {}
    plugins = settings.get("enabledPlugins") if isinstance(settings, dict) else None
    if isinstance(plugins, dict) and any(k.split("@")[0] == "heph" and v for k, v in plugins.items()):
        found.append(f"{SETTINGS} enables the heph plugin")
    return found


def detect_pm(root: Path, name: str, manifest: dict, forced: str | None) -> str:
    if is_python(name, manifest):
        if forced and forced != "uv":
            raise Decision(f"The {name} stack uses uv; --pm {forced} does not apply.",
                           "Run again without --pm.")
        return "uv"
    if forced:
        return forced
    found = sorted({pm for f, pm in LOCKFILES.items() if (root / f).exists()})
    if len(found) == 1:
        return found[0]
    pkg = read_json(root / "package.json") or {}
    declared = str(pkg.get("packageManager", "")).split("@")[0]
    if declared in WEB_PMS and (not found or declared in found):
        return declared
    if found:
        raise Decision(f"Several lockfiles found ({', '.join(found)}); cook cannot tell which package manager this project uses.",
                       f"Run again with --pm {'|'.join(found)}.")
    raise Decision("No lockfile found, so cook cannot tell which package manager this project uses.",
                   "Run again with --pm npm|pnpm|yarn|bun.")


# --------------------------------------------------------------------------
# planning


@dataclass
class Plan:
    root: Path
    stack: str
    stack_dir: Path
    manifest: dict
    pm: str
    mode: str = "fresh"
    ops: list[dict] = field(default_factory=list)
    backups: list[str] = field(default_factory=list)
    commands: dict = field(default_factory=dict)
    lint_skipped: bool = False
    report: list[str] = field(default_factory=list)
    packages: list[str] = field(default_factory=list)
    install: list[dict] = field(default_factory=list)
    layer_plan: object = None
    keep: list[str] = field(default_factory=list)
    no_install: bool = False
    swaps: list[str] = field(default_factory=list)       # P4: packages cook replaces
    lint_configs: list[str] = field(default_factory=list)  # P3: the project's own, protected
    layout: dict = field(default_factory=dict)            # P1: python src/flat choice
    blockers: list[str] = field(default_factory=list)     # F5: must be fixed first
    created_dirs: list[str] = field(default_factory=list)  # F4: folders setup creates

    def paths(self) -> list[str]:
        """Every project path apply writes (git-visible), lock included."""
        out = []
        for op in self.ops:
            out.append(op["path"])
        if not self.no_install:
            for step in self.install:
                out.extend(step["touches"])
        out += [COOK_GITIGNORE, LOCK]
        return list(dict.fromkeys(out))


def spec_name(spec: str, python: bool) -> str:
    if python:
        m = re.match(r"[A-Za-z0-9._-]+", spec)
        return re.sub(r"[-_.]+", "-", m.group(0)).lower() if m else spec
    # "@scope/pkg@range", "pkg@npm:@scope/alias@range": the name ends at the
    # first "@" after a leading scope "@".
    at = spec.find("@", 1 if spec.startswith("@") else 0)
    return spec[:at] if at > 0 else spec


def tool_specs(manifest: dict) -> list[str]:
    tools = manifest.get("installTools") or []
    if isinstance(tools, dict):
        return [f"{k}@{v}" for k, v in tools.items()]
    return [str(t) for t in tools]


def web_packages(plan: Plan, owned: set[str]) -> list[str]:
    present = project_deps(plan.root)
    pkg = read_json(plan.root / "package.json") or {}
    have = {**(pkg.get("dependencies") or {}), **(pkg.get("devDependencies") or {})}
    specs = [f"{k}@{v}" for k, v in (plan.manifest.get("devDependencies") or {}).items()]
    specs += tool_specs(plan.manifest)
    out = []
    for s in specs:
        name = spec_name(s, False)
        want = s[len(name) + 1:]
        if plan.lint_skipped and LINTER_PACKAGE.search(name):
            continue
        if name == "typescript" and want.startswith("npm:"):
            # P4: the TS 6 alias exists only for typescript-eslint. No ESLint, no swap.
            if plan.lint_skipped:
                continue
            before = have.get(name) if name not in owned else None
            plan.swaps.append(f"typescript: {before or 'not installed'} -> TS 6 compatibility alias for "
                              f"ESLint ({want}); tsc still runs TS 7 via @typescript/native")
            out.append(s)
            continue
        if name in present and name not in owned:
            if have.get(name) != want:
                plan.report.append(f"kept the project's {name}@{have.get(name)} (stack wants {want})")
            continue
        out.append(s)
    return out


def python_dev_specs(stack_dir: Path, manifest: dict) -> list[str]:
    specs: list[str] = []
    for f in manifest.get("files", []):
        if f["to"] == "pyproject.toml":
            data = tomllib.loads((stack_dir / f["from"]).read_text(encoding="utf-8"))
            specs = list((data.get("dependency-groups") or {}).get("dev") or [])
    return specs + [t for t in tool_specs(manifest) if spec_name(t, True) not in
                    {spec_name(s, True) for s in specs}]


def python_packages(plan: Plan, owned: set[str]) -> list[str]:
    data = tomllib.loads((plan.root / "pyproject.toml").read_text(encoding="utf-8"))
    have = set()
    groups = data.get("dependency-groups") or {}
    for group in groups.values():
        have |= {spec_name(s, True) for s in group if isinstance(s, str)}
    have |= {spec_name(s, True) for s in (data.get("project") or {}).get("dependencies") or []}
    out = []
    for s in python_dev_specs(plan.stack_dir, plan.manifest):
        name = spec_name(s, True)
        if plan.lint_skipped and LINTER_PACKAGE.search(name):
            continue
        if name in have and name not in owned:
            continue
        out.append(s)
    return out


def plan_install(plan: Plan, pyproject_existed: bool, owned: set[str]) -> None:
    root = plan.root
    if plan.pm == "uv":
        if not pyproject_existed:
            plan.packages = python_dev_specs(plan.stack_dir, plan.manifest)
            cmd = ["uv", "sync"]
            touches = ["uv.lock", ".venv"]
        else:
            plan.packages = python_packages(plan, owned)
            if not plan.packages:
                return
            cmd = ["uv", "add", "--dev", *plan.packages]
            touches = ["pyproject.toml", "uv.lock", ".venv"]
    else:
        plan.packages = web_packages(plan, owned)
        if not plan.packages:
            return
        cmd = [*ADD_DEV[plan.pm], *plan.packages]
        touches = ["package.json", PM_LOCKFILE[plan.pm], "node_modules"]
    # Only paths that change: an existing directory is not recorded.
    touches = [t for t in touches if not ((root / t).is_dir())]
    plan.install.append({"cmd": cmd, "touches": touches})


def floor_ops(plan: Plan) -> list[dict]:
    floor = plan.manifest.get("floor")
    if not floor:
        return []
    ops = []
    dest = Path(COOK_DIR) / plan.stack
    cfg = plan.stack_dir / floor.get("config", "")
    if floor.get("config") and cfg.is_file():
        ops.append({"kind": "floor", "path": (dest / floor["config"]).as_posix(), "src": str(cfg)})
    else:
        plan.report.append(f"stack has no floor config at {floor.get('config')}; floor not installed")
    rules = plan.stack_dir / floor.get("rules", "")
    if floor.get("rules") and rules.is_dir():
        for f in sorted(p for p in rules.rglob("*") if p.is_file()):
            ops.append({"kind": "floor",
                        "path": (dest / floor["rules"] / f.relative_to(rules)).as_posix(),
                        "src": str(f)})
    return ops


def resolve_commands(plan: Plan) -> dict:
    src = get(plan.layer_plan, "commands") or plan.manifest.get("commands") or {}
    cmds = {k: src[k] for k in LOCK_COMMANDS if src.get(k)}
    floor = plan.manifest.get("floor")
    if floor and floor.get("config") and "floor" not in cmds:
        runner = "uv run ast-grep" if plan.pm == "uv" else "ast-grep"
        cfg = f"{COOK_DIR}/{plan.stack}/{floor['config']}"
        cmds["floor"] = f"{runner} scan -c {cfg}"
        cmds["floorFile"] = f"{runner} scan -c {cfg} {{file}}"
    if plan.lint_skipped and not get(plan.layer_plan, "commands"):
        cmds.pop("lint", None)
        cmds.pop("lintFile", None)
    return cmds


def gitignore_op(plan: Plan) -> dict | None:
    lines = plan.manifest.get("gitignore") or []
    path = plan.root / ".gitignore"
    text = path.read_text(encoding="utf-8") if path.is_file() else ""
    have = {ln.strip() for ln in text.splitlines()}
    missing = [ln for ln in lines if ln.strip() not in have]
    if not missing:
        return None
    lead = "" if not text or text.endswith("\n") else "\n"
    inserted = lead + "\n".join(missing) + "\n"
    return {"kind": "append", "path": ".gitignore", "action": "appended", "inserted": inserted,
            "lines": missing}


def hooks_op(plan: Plan) -> dict | None:
    settings = read_json(plan.root / SETTINGS) if (plan.root / SETTINGS).exists() else {}
    if settings is None:
        raise CookError(f"{SETTINGS} is not valid JSON; fix it and run setup again.")
    existing = settings.get("hooks") or {}
    events = []
    for event in hook_entries():
        groups = existing.get(event) or []
        if any(has_marker(g) for g in groups):
            continue
        if event == "PostToolUse" and any(OTHER_LINT_HOOK.search(json.dumps(g)) for g in groups):
            plan.report.append("another lint hook already runs after edits; cook adds no PostToolUse hook")
            continue
        events.append(event)
    if not events:
        return None
    return {"kind": "hooks", "path": SETTINGS, "action": "hooks", "events": events}


def python_layout(root: Path) -> dict:
    """P1: packaging on for one src/<pkg>/__init__.py package, off otherwise."""
    pkgs = sorted(p.parent.name for p in root.glob("src/*/__init__.py")
                  if p.parent.name.isidentifier())
    if len(pkgs) == 1:
        return {"layout": "src", "package": pkgs[0], "packaging": True,
                "line": f"Python layout: src package (src/{pkgs[0]}/) -> packaging on "
                        f"(uv_build installs it as `{pkgs[0]}`)"}
    if pkgs:
        return {"layout": "src-many", "package": None, "packaging": False,
                "line": f"Python layout: {len(pkgs)} src packages ({', '.join(pkgs)}) -> packaging off "
                        "(no build step; pytest imports from src/)"}
    return {"layout": "flat", "package": None, "packaging": False,
            "line": "Python layout: flat scripts -> packaging off (no build step)"}


def packaged_pyproject(text: str, pkg: str) -> str:
    """The stack's pyproject (packaging off) turned into a built src package."""
    new = text.replace('\nname = "app"\n', f'\nname = "{pkg}"\n', 1)
    new = re.sub(r"^package = false[^\n]*\n", "", new, count=1, flags=re.M)
    new = new.replace("\n[tool.uv]\n", "\n" + BUILD_SYSTEM + "[tool.uv]\n", 1)
    try:
        data = tomllib.loads(new)
    except tomllib.TOMLDecodeError as exc:
        raise CookError(f"stack pyproject.toml did not convert to a packaged project: {exc}") from exc
    if (data.get("project", {}).get("name") != pkg or "build-system" not in data
            or data.get("tool", {}).get("uv", {}).get("package") is False):
        raise CookError("stack pyproject.toml changed shape; cook cannot turn packaging on. Reinstall cook.")
    return new


def uv_version() -> str | None:
    try:
        r = subprocess.run(["uv", "--version"], capture_output=True, text=True, timeout=30, check=False)
    except (OSError, subprocess.TimeoutExpired):
        return None
    m = re.search(r"\buv (\d+(?:\.\d+)*)", r.stdout)
    return m.group(1) if m else None


def _vtuple(v: str) -> tuple[int, ...]:
    return tuple(int(x) for x in re.findall(r"\d+", v)[:3])


def version_ok(have: str, spec: str) -> bool:
    """`have` meets a simple PEP 440-style range like ">=0.13" or ">=0.13,<1"."""
    ops = {">=": lambda a, b: a >= b, ">": lambda a, b: a > b, "<=": lambda a, b: a <= b,
           "<": lambda a, b: a < b, "==": lambda a, b: a == b}
    h = _vtuple(have)
    for clause in spec.split(","):
        m = re.match(r"\s*(>=|<=|==|>|<)\s*([\d.]+)", clause)
        if not m:
            continue
        want = _vtuple(m.group(2))
        n = max(len(h), len(want))
        if not ops[m.group(1)](h + (0,) * (n - len(h)), want + (0,) * (n - len(want))):
            return False
    return True


def tool_blockers(manifest: dict) -> list[str]:
    """F5: a uv too old for the stack fails the install and every hook; stop first."""
    need = (manifest.get("targets") or {}).get("uv")
    if not need:
        return []
    have = uv_version()
    if have is None:
        return [f"uv is not installed, and this stack needs uv {need}. Install uv "
                "(https://docs.astral.sh/uv/), then run setup again."]
    if not version_ok(have, need):
        return [f"uv {have} is older than this stack needs ({need}). Run `uv self update` "
                "(or `brew upgrade uv` if Homebrew installed it), then run setup again."]
    return []


def project_lint_configs(root: Path, python: bool) -> list[str]:
    try:
        import cook_layer  # noqa: PLC0415
    except ImportError:
        return []
    return cook_layer.lint_config_files(root, python)


def created_dirs(root: Path, paths: list[str]) -> list[str]:
    """Folders apply will create (outside .cook/), deepest first."""
    out: set[str] = set()
    for p in paths:
        if p == COOK_DIR or p.startswith(COOK_DIR + "/"):
            continue
        for parent in Path(p).parents:
            if parent == Path(".") or (root / parent).exists():
                break
            out.add(parent.as_posix())
    return sorted(out, key=lambda d: (-d.count("/"), d))


def plan_setup(root: Path, stack: str | None = None, pm: str | None = None, *,
               no_install: bool = False, keep: list[str] | None = None,
               owned: set[str] | None = None, with_hooks: bool = True) -> Plan:
    stacks = load_stacks()
    if stack:
        if stack not in stacks:
            raise Decision(f"Unknown stack '{stack}'.", f"Run again with --stack {'|'.join(stacks)}.")
        name = stack
    else:
        found = detect_stacks(root, stacks)
        if len(found) != 1:
            why = ("No cook stack matches this folder." if not found else
                   f"This folder matches several stacks ({', '.join(found)}).")
            opts = found or list(stacks)
            raise Decision(why, *[f"  {n}: {stacks[n][1].get('version', '?')}" for n in opts],
                           f"Run again with --stack {'|'.join(opts)}.")
        name = found[0]
    stack_dir, manifest = stacks[name]
    plan = Plan(root=root, stack=name, stack_dir=stack_dir, manifest=manifest,
                pm=detect_pm(root, name, manifest, pm), no_install=no_install,
                keep=list(keep or []))
    pyproject_existed = (root / "pyproject.toml").is_file()
    python = is_python(name, manifest)
    if not no_install:
        plan.blockers = tool_blockers(manifest)

    layer = load_layer()
    targets = [f["to"] for f in manifest.get("files", [])]
    conflicts = [t for t in targets if (root / t).exists() and t not in plan.keep]
    if layer is not None:
        lp = layer.plan(root, stack_dir, manifest)
        lp_actions = [a for a in (get(lp, "actions") or []) if a.get("path") not in plan.keep]
        if isinstance(lp, dict):
            lp["actions"] = lp_actions
        else:
            lp.actions = lp_actions
        plan.layer_plan = lp
        plan.mode = get(lp, "mode") or ("layered" if conflicts else "fresh")
        plan.lint_skipped = bool(get(lp, "lint_skipped"))
        plan.report += list(get(lp, "report") or [])
    elif conflicts:
        raise CookError("This project already has config files the stack provides "
                        f"({', '.join(conflicts)}), and the layering module (cook_layer.py) "
                        "is not installed. Reinstall cook.")
    layer_paths = {a["path"] for a in get(plan.layer_plan, "actions") or []}
    layer_globs = [entry.get("file", "") for entry in manifest.get("layer") or []]
    # Layered mode never copies what cook_layer lists in skip_files (e.g. a
    # vitest.config.ts that would shadow the project's vite.config.ts).
    skip = set(get(plan.layer_plan, "skip_files") or []) if plan.mode == "layered" else set()

    # 1. Stack files into the project (fresh: all; layered: the ones nothing layers).
    for f in manifest.get("files", []):
        to = f["to"]
        if to in plan.keep or to in layer_paths or to in skip:
            continue
        if (root / to).exists():
            plan.report.append(f"kept the project's {to}")
            continue
        if plan.mode == "layered" and any(fnmatch.fnmatch(to, g) for g in layer_globs):
            continue
        op = {"kind": "create", "path": to, "action": "created", "src": str(stack_dir / f["from"])}
        if python and to == "pyproject.toml":
            plan.layout = python_layout(root)
            if plan.layout["packaging"]:
                op["content"] = packaged_pyproject((stack_dir / f["from"]).read_text(encoding="utf-8"),
                                                   plan.layout["package"])
        plan.ops.append(op)
    # 2. Layered configs (cook_layer decides what and where).
    for a in get(plan.layer_plan, "actions") or []:
        plan.ops.append({"kind": "layer", "path": a["path"], "action": a.get("action", "layered"),
                         "inserted": a.get("inserted"), "reason": a.get("reason", "")})
    # 3. Security floor into .cook/<stack>/floor/.
    plan.ops += [dict(op, action="created") for op in floor_ops(plan)]
    # 4. .gitignore, 5. hooks.
    for op in (gitignore_op(plan), hooks_op(plan) if with_hooks else None):
        if op:
            plan.ops.append(op)
    # 6. Packages.
    plan_install(plan, pyproject_existed, owned or set())
    if is_python(name, manifest) and not pyproject_existed and any((root / r).is_file() for r in ("requirements.txt",)):
        plan.report.append("requirements.txt found: move its dependencies with `uv add -r requirements.txt`")
    plan.commands = resolve_commands(plan)
    plan.lint_configs = project_lint_configs(root, python)
    plan.created_dirs = created_dirs(root, [op["path"] for op in plan.ops])
    # Pre-existing files apply modifies get a backup.
    plan.backups = [p for p in plan.paths() if p not in (LOCK, COOK_GITIGNORE)
                    and not p.startswith(COOK_DIR + "/") and (root / p).is_file()]
    return plan


# --------------------------------------------------------------------------
# rendering


def plan_json(plan: Plan) -> dict:
    ops = [{k: v for k, v in op.items() if k not in ("src", "content")} for op in plan.ops]
    return {"stack": plan.stack, "stackVersion": plan.manifest.get("version"), "mode": plan.mode,
            "packageManager": plan.pm, "ops": ops, "backups": plan.backups,
            "pythonLayout": {k: v for k, v in plan.layout.items() if k != "line"} or None,
            "swaps": plan.swaps, "protectProjectLintConfig": plan.lint_configs,
            "blockers": plan.blockers,
            "install": [] if plan.no_install else plan.install,
            "installSkipped": plan.no_install and bool(plan.install),
            "packages": plan.packages, "commands": plan.commands,
            "lintSkipped": plan.lint_skipped, "report": plan.report, "paths": plan.paths()}


def render_plan(plan: Plan, *, shared: bool = True, where: str | None = None) -> list[str]:
    out = [f"cook stack {plan.stack} {plan.manifest.get('version')} - mode {plan.mode}, "
           f"package manager {plan.pm}"]
    out += [f"Blocker: {b}" for b in plan.blockers]
    if plan.layout:
        out.append(plan.layout["line"])
    groups = {"create": "Create", "layer": "Layer (one-line extend)", "floor": "Security floor",
              "append": "Append", "hooks": "Hooks"}
    for kind, title in groups.items():
        ops = [op for op in plan.ops if op["kind"] == kind]
        if not ops:
            continue
        out.append(f"{title}:")
        for op in ops:
            if kind == "append":
                out.append(f"  {op['path']}: {', '.join(op['lines'])}")
            elif kind == "hooks":
                out.append(f"  {op['path']}: {', '.join(op['events'])}")
            elif kind == "layer":
                ins = (op.get("inserted") or "").strip().replace("\n", " / ")
                out.append(f"  {op['path']} ({op['action']}){': ' + ins if ins else ''}")
            else:
                out.append(f"  {op['path']}")
    for step in plan.install:
        tag = " (skipped: --no-install)" if plan.no_install else ""
        tag += f" (in {where}/)" if where and where != "." else ""
        out.append(f"Install{tag}: {' '.join(step['cmd'])}")
        if not plan.no_install:
            out.append(f"  changes: {', '.join(step['touches'])}")
    for s in plan.swaps:
        out.append(f"Package swap: {s}")
    if plan.lint_configs:
        out.append(f"Protect (the project's own lint config; the agent may not edit it): "
                   f"{', '.join(plan.lint_configs)}")
    if plan.backups and shared:
        out.append(f"Back up to {BACKUP}/: {', '.join(plan.backups)}")
    if shared:
        out.append(f"Record: {LOCK} (+ {COOK_GITIGNORE})")
    if plan.lint_skipped:
        out.append("Lint: skipped (the project has its own linter); typecheck and the floor still run")
    for r in plan.report:
        out.append(f"Note: {r}")
    return out


# --------------------------------------------------------------------------
# apply


def backup(root: Path, paths: list[str]) -> dict[str, str]:
    made = {}
    for p in paths:
        src = root / p
        dest = root / BACKUP / p
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, dest)
        made[p] = f"{BACKUP}/{p}"
    return made


def merge_hooks(settings: dict, events: list[str]) -> dict:
    entries = hook_entries()
    hooks = settings.setdefault("hooks", {})
    for event in events:
        hooks.setdefault(event, []).extend(copy.deepcopy(entries[event]))
    return settings


def strip_hooks(settings: dict) -> dict:
    hooks = settings.get("hooks")
    if not isinstance(hooks, dict):
        return settings
    for event in list(hooks):
        groups = []
        for g in hooks[event]:
            inner = [h for h in g.get("hooks", []) if HOOK_MARKER not in json.dumps(h)]
            if inner:
                groups.append({**g, "hooks": inner})
            elif not g.get("hooks"):
                groups.append(g)
        if groups:
            hooks[event] = groups
        else:
            del hooks[event]
    if not hooks:
        del settings["hooks"]
    return settings


def run_install(plan: Plan) -> tuple[bool, float, str]:
    t0 = time.monotonic()
    for step in plan.install:
        try:
            r = subprocess.run(step["cmd"], cwd=plan.root, capture_output=True, text=True,
                               timeout=1800, check=False)
        except (OSError, subprocess.TimeoutExpired) as exc:
            return False, time.monotonic() - t0, f"{' '.join(step['cmd'][:3])}: {exc}"
        if r.returncode != 0:
            tail = "\n".join((r.stdout + r.stderr).strip().splitlines()[-15:])
            return False, time.monotonic() - t0, tail
    return True, time.monotonic() - t0, ""


def apply_setup(plan: Plan, *, packages_owned: list[str] | None = None) -> dict:
    root = plan.root
    (root / COOK_DIR).mkdir(exist_ok=True)
    (root / COOK_GITIGNORE).write_text("backup/\n", encoding="utf-8")
    backups = backup(root, plan.backups)
    changes: list[dict] = []

    def change(path, action, inserted=None):
        c = {"path": path, "action": action, "sha256After": None,
             "backup": backups.get(path)}
        if inserted is not None:
            c["inserted"] = inserted
        changes.append(c)

    for op in plan.ops:
        dest = root / op["path"]
        if op["kind"] in ("create", "floor"):
            dest.parent.mkdir(parents=True, exist_ok=True)
            if op.get("content") is not None:
                dest.write_text(op["content"], encoding="utf-8")
            else:
                shutil.copyfile(op["src"], dest)
            change(op["path"], "created")
        elif op["kind"] == "append":
            with dest.open("a", encoding="utf-8") as fh:
                fh.write(op["inserted"])
            change(op["path"], "appended", op["inserted"])
        elif op["kind"] == "hooks":
            settings = read_json(dest) if dest.exists() else {}
            write_json(dest, merge_hooks(settings, op["events"]))
            change(op["path"], "hooks")
    if get(plan.layer_plan, "actions"):
        layer = load_layer()
        for c in layer.apply(root, plan.layer_plan) or []:
            c = dict(c)
            c.setdefault("backup", None)
            if c.get("backup") is None:
                c["backup"] = backups.get(c["path"])
            changes.append(c)
    for p in plan.keep:
        change(p, "created")

    installed_ok, seconds, err = True, 0.0, ""
    added: list[str] = []
    if plan.install and not plan.no_install:
        installed_ok, seconds, err = run_install(plan)
        for step in plan.install:
            for t in step["touches"]:
                if (root / t).exists():
                    change(t, "installed")
        if installed_ok:
            added = list(plan.packages)
    for c in changes:
        c["sha256After"] = sha256(root / c["path"])
    protected = list(plan.manifest.get("protectedFiles") or [])
    protected += [f for f in plan.lint_configs if f not in protected]
    if not plan.install:
        install = {"status": "none"}
    elif plan.no_install:
        install = {"status": "skipped", "commands": [" ".join(s["cmd"]) for s in plan.install]}
    else:
        install = {"status": "ok" if installed_ok else "failed",
                   "commands": [" ".join(s["cmd"]) for s in plan.install]}
        if not installed_ok:
            install["error"] = err
    lock = {
        "lockVersion": LOCK_VERSION,
        "cookVersion": COOK_VERSION,
        "createdAt": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "parts": [{
            "root": ".",
            "stack": plan.stack,
            "stackVersion": plan.manifest.get("version"),
            "source": "cook",
            "mode": plan.mode,
            "packageManager": plan.pm,
            "commands": plan.commands,
            "lintSkipped": plan.lint_skipped,
            "protectedFiles": protected,
            "fileGlobs": list(plan.manifest.get("fileGlobs") or FALLBACK_GLOBS.get(plan.stack, [])),
        }],
        "changes": changes,
        "packagesAdded": added or list(packages_owned or []),
        "createdDirs": plan.created_dirs,
        "install": install,
    }
    write_json(root / LOCK, lock)
    return {"lock": lock, "installed": installed_ok, "installSeconds": round(seconds, 1),
            "installError": err}


# --------------------------------------------------------------------------
# remove


def plan_remove(root: Path, lock: dict, *, keep_edited_created: bool = False) -> list[dict]:
    """One step per path, newest first. kinds: restore, delete, strip, leave, gone."""
    by_path: dict[str, list[dict]] = {}
    for c in lock.get("changes", []):
        by_path.setdefault(c["path"], []).append(c)
    steps = []
    for path in reversed(list(by_path)):
        cs = by_path[path]
        p = root / path
        bak = next((c["backup"] for c in cs if c.get("backup")), None)
        final = cs[-1].get("sha256After")
        actions = {c["action"] for c in cs}
        if path.startswith(COOK_DIR + "/") and not path.startswith(STACKS_REL + "/"):
            continue  # .cook/ goes as a whole (custom stacks only when unchanged)
        if not p.exists() and not p.is_symlink():
            steps.append({"path": path, "kind": "gone", "note": "already gone"})
        elif final is None and p.is_dir():
            steps.append({"path": path, "kind": "delete", "dir": True})
        elif sha256(p) == final:
            steps.append({"path": path, "kind": "restore" if bak else "delete", "backup": bak})
        elif "hooks" in actions:
            steps.append({"path": path, "kind": "strip", "how": "hooks", "created": not bak})
        elif "appended" in actions and actions <= {"appended"}:
            steps.append({"path": path, "kind": "strip", "how": "append", "created": not bak,
                          "inserted": cs[-1].get("inserted", "")})
        elif "layered" in actions:
            step = {"path": path, "kind": "strip", "how": "layer", "change": cs[-1]}
            owner = owning_part(lock, path)
            if owner != ".":
                step["partRoot"] = owner
            steps.append(step)
        else:
            hint = ""
            if "installed" in actions:
                hint = " Remove cook's packages with your package manager if you no longer want them."
            steps.append({"path": path, "kind": "leave",
                          "note": f"{path} changed since setup; left as it is.{hint}"})
    return steps


def reinstall_commands(steps: list[dict]) -> list[str]:
    """F2: restoring a lockfile leaves installed packages out of step with it."""
    out = []
    for s in steps:
        if s["kind"] != "restore":
            continue
        name = s["path"].rsplit("/", 1)[-1]
        pm = "uv" if name == "uv.lock" else LOCKFILES.get(name)
        if pm and REINSTALL[pm] not in out:
            out.append(REINSTALL[pm])
    return out


def reinstall_lines(cmds: list[str]) -> list[str]:
    return [f"Next: run `{c}` to bring installed packages back in line with the restored lockfile "
            "(cook does not run it)." for c in cmds]


def clean_created_dirs(root: Path, dirs: list[str]) -> None:
    """F4: drop __pycache__ inside folders cook created, then the folder if empty.
    __pycache__ anywhere else is never touched."""
    for d in dirs:
        p = root / d
        if not p.is_dir() or p.is_symlink():
            continue
        for cache in sorted(p.rglob("__pycache__"), key=lambda x: -len(x.parts)):
            if cache.is_dir() and not cache.is_symlink():
                shutil.rmtree(cache, ignore_errors=True)
        try:
            p.rmdir()
        except OSError:
            pass


def render_remove(steps: list[dict]) -> list[str]:
    words = {"restore": "restore the original", "delete": "delete (cook created it)",
             "strip": "remove cook's part", "leave": "leave (edited since setup)",
             "gone": "nothing (already gone)"}
    out = ["cook remove:"]
    for s in steps:
        out.append(f"  {s['path']}: {words[s['kind']]}")
    if any(s["kind"] == "leave" and s["path"].startswith(COOK_DIR + "/") for s in steps):
        out.append(f"  {COOK_DIR}/: delete (except the edited files above)")
    else:
        out.append(f"  {COOK_DIR}/: delete")
    return out


def apply_remove(root: Path, steps: list[dict], dirs: list[str] | None = None) -> list[str]:
    warnings = []
    for s in steps:
        p = root / s["path"]
        kind = s["kind"]
        if kind == "restore":
            shutil.copy2(root / s["backup"], p)
        elif kind == "delete":
            remove_path(p)
            prune_empty_dirs(root, p.parent)
        elif kind == "strip" and s["how"] == "hooks":
            data = read_json(p)
            if data is None:
                warnings.append(f"{s['path']} is not valid JSON; remove cook's hook entries by hand")
                continue
            data = strip_hooks(data)
            if s["created"] and not data:
                remove_path(p)
                prune_empty_dirs(root, p.parent)
            else:
                write_json(p, data)
        elif kind == "strip" and s["how"] == "append":
            text = p.read_text(encoding="utf-8")
            ins = s["inserted"]
            if ins and ins in text:
                i = text.rfind(ins)
                text = text[:i] + text[i + len(ins):]
                if s["created"] and not text.strip():
                    remove_path(p)
                else:
                    p.write_text(text, encoding="utf-8")
            else:
                warnings.append(f"{s['path']}: cook's lines were edited; left as it is")
        elif kind == "strip" and s["how"] == "layer":
            layer = load_layer()
            where, change = root, s["change"]
            if s.get("partRoot"):
                # cook_layer works relative to the part; the backup sits at the repo root.
                where = root / s["partRoot"]
                change = dict(change, path=s["path"][len(s["partRoot"]) + 1:])
                if change.get("backup"):
                    change["backup"] = str(root / change["backup"])
            msg = layer.revert(where, change) if layer else "cook_layer.py missing"
            if msg:
                warnings.append(f"{s['path']}: {msg}")
        elif kind == "leave":
            warnings.append(s["note"])
    clean_created_dirs(root, list(dirs or []))
    kept = {s["path"] for s in steps if s["kind"] == "leave" and s["path"].startswith(COOK_DIR + "/")}
    if kept:
        remove_cook_dir_except(root, kept)
    else:
        shutil.rmtree(root / COOK_DIR, ignore_errors=True)
    return warnings


def remove_cook_dir_except(root: Path, keep: set[str]) -> None:
    """Delete `.cook/` but the files in `keep` (custom stacks edited since setup)."""
    base = root / COOK_DIR
    if not base.is_dir():
        return
    for p in sorted(base.rglob("*"), key=lambda x: x.as_posix(), reverse=True):
        if p.is_dir() and not p.is_symlink():
            try:
                p.rmdir()
            except OSError:
                pass
        elif rel(root, p) not in keep:
            p.unlink()
    try:
        base.rmdir()
    except OSError:
        pass


# --------------------------------------------------------------------------
# status / update


def read_lock(root: Path) -> dict | None:
    return read_json(root / LOCK) if (root / LOCK).exists() else None


def status_of(root: Path) -> dict:
    lock = read_lock(root)
    if lock is None:
        return {"installed": False}
    stacks = load_stacks()
    parts = []
    for part in lock.get("parts", []):
        if part.get("source") == "custom":
            parts.append(custom_status(root, lock, part, stacks))
            continue
        current = stacks.get(part["stack"], (None, {}))[1].get("version")
        parts.append({"root": part["root"], "stack": part["stack"],
                      "stackVersion": part.get("stackVersion"), "currentVersion": current,
                      "upToDate": current == part.get("stackVersion"), "mode": part.get("mode")})
    edited, missing = [], []
    for c in lock.get("changes", []):
        p = root / c["path"]
        if c.get("sha256After") is None:
            if not p.exists():
                missing.append(c["path"])
            continue
        h = sha256(p)
        if h is None:
            missing.append(c["path"])
        elif h != c["sha256After"]:
            edited.append(c["path"])
    settings = read_json(root / SETTINGS) or {}
    hooks = [e for e, gs in (settings.get("hooks") or {}).items() if any(has_marker(g) for g in gs)]
    out = {"installed": True, "cookVersion": lock.get("cookVersion"), "parts": parts,
           "edited": sorted(set(edited)), "missing": sorted(set(missing)), "hooks": hooks,
           "install": lock.get("install") or {}}
    if any(p.get("source") == "custom" and p.get("repoOk") for p in parts) and git_id_fill(root, lock):
        out["gitIdMissing"] = True  # R4; only ever present for custom parts
    return out


def render_status(st: dict) -> list[str]:
    if not st["installed"]:
        return ["cook stack: not set up here. Run `cook_stack.py setup` to see the plan."]
    out = []
    for p in st["parts"]:
        if p.get("source") == "custom":
            out += render_custom_status(p)
            continue
        ver = "current" if p["upToDate"] else f"update available: {p['currentVersion']} (run `cook_stack.py update`)"
        out.append(f"cook stack {p['stack']} {p['stackVersion']} at {p['root']} ({p['mode']}) - {ver}")
    out.append(f"Hooks: {', '.join(st['hooks']) or 'none (missing from ' + SETTINGS + ')'}")
    if st["edited"]:
        out.append(f"Edited since setup: {', '.join(st['edited'])}")
    if st["missing"]:
        out.append(f"Missing since setup: {', '.join(st['missing'])}")
    inst = st.get("install") or {}
    cmds = " && ".join(inst.get("commands") or [])
    if inst.get("status") == "failed":
        first = next((ln for ln in str(inst.get("error", "")).splitlines() if ln.strip()), "")
        out.append(f"Install failed at setup (`{cmds}`){': ' + first if first else ''}. "
                   f"The tools may be missing, so hooks can fail. Fix it, then run `{cmds}`.")
    elif inst.get("status") == "skipped":
        out.append(f"Install was skipped at setup (--no-install). Run `{cmds}` to install the tools.")
    if st.get("gitIdMissing"):
        out.append(GIT_ID_LINE + "Run `cook_stack.py update --apply` to record its git identity, "
                   "so clones of this repo can use them too.")
    return out


SNAPSHOT_SKIP = {"node_modules", ".venv", ".git", "__pycache__"}


def snapshot(root: Path, lock: dict, dest: Path) -> None:
    """Copy what setup/remove read or write (not the whole tree) into dest."""
    wanted = {c["path"] for c in lock.get("changes", [])}
    for r in [str(p.get("root") or ".") for p in lock.get("parts", [])] or ["."]:
        for _n, (_d, m) in load_stacks().items():
            wanted |= {pjoin(r, f["to"]) for f in m.get("files", [])}
        if r != "." and (root / r).is_dir():
            wanted |= {pjoin(r, p.name) for p in (root / r).iterdir() if p.is_file()}
    wanted |= {SETTINGS, ".gitignore", ".python-version"}
    for p in root.iterdir():
        if p.is_file():
            wanted.add(p.name)
    for w in sorted(wanted):
        src = root / w
        if src.is_file():
            (dest / w).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src, dest / w)
        elif src.is_dir() and src.name not in SNAPSHOT_SKIP:
            shutil.copytree(src, dest / w, dirs_exist_ok=True)
    shutil.copytree(root / COOK_DIR, dest / COOK_DIR, dirs_exist_ok=True)


def update_inputs(root: Path, lock: dict) -> tuple[str, str, list[str], set[str]]:
    part = lock["parts"][0]
    steps = plan_remove(root, lock)
    created = {c["path"] for c in lock.get("changes", []) if c["action"] == "created"}
    keep = [s["path"] for s in steps if s["kind"] == "leave" and s["path"] in created]
    owned = {spec_name(s, part.get("packageManager") == "uv") for s in lock.get("packagesAdded", [])}
    return part["stack"], part.get("packageManager"), keep, owned


def run_update(root: Path, lock: dict, *, no_install: bool) -> tuple[list[str], dict]:
    """Remove, then set up again against the current stack version."""
    stack, pm, keep, owned = update_inputs(root, lock)
    steps = plan_remove(root, lock)
    for s in steps:
        if s["path"] in keep:
            s["kind"] = "keep"
    warnings = apply_remove(root, [s for s in steps if s["kind"] != "keep"], lock.get("createdDirs"))
    plan = plan_setup(root, stack, None if pm == "uv" else pm, no_install=no_install,
                      keep=keep, owned=owned)
    res = apply_setup(plan, packages_owned=lock.get("packagesAdded") if no_install else None)
    warnings += [f"{k}: you edited cook's copy, so the new stack version of it was not applied" for k in keep]
    return warnings, res


def file_diff(a: Path, b: Path, label: str, limit: int = 40) -> list[str]:
    def lines(p):
        try:
            return p.read_text(encoding="utf-8").splitlines() if p.is_file() else []
        except UnicodeDecodeError:
            return ["<binary>"]
    d = list(difflib.unified_diff(lines(a), lines(b), f"a/{label}", f"b/{label}", lineterm="", n=1))
    return d[:limit] + ([f"... {len(d) - limit} more diff lines"] if len(d) > limit else [])


def preview_update(root: Path, lock: dict) -> tuple[list[str], dict]:
    """Run the update on a copy of the project's relevant files; diff the result."""
    with tempfile.TemporaryDirectory(prefix="cook-update-") as tmp:
        sim = Path(tmp)
        snapshot(root, lock, sim)
        warnings, res = run_update(sim, lock, no_install=True)
        new_lock = res["lock"]
        paths = sorted({c["path"] for c in lock["changes"]} | {c["path"] for c in new_lock["changes"]})
        out = []
        for p in paths:
            if p.startswith(COOK_DIR + "/") and not p.endswith((".yml", ".yaml", ".json", ".toml", ".js")):
                continue
            d = file_diff(root / p, sim / p, p)
            if d:
                out += d
        out += file_diff(root / LOCK, sim / LOCK, LOCK, limit=60)
    return out + [f"Warning: {w}" for w in warnings], new_lock


# --------------------------------------------------------------------------
# parts (v1.8.0): several folders, cook stacks and custom stacks


def load_detect():
    try:
        import cook_detect  # noqa: PLC0415
    except ImportError:
        return None
    return cook_detect


def repo_id(root: Path) -> str:
    """E4 repo identity, from cook_hook (one source of truth)."""
    import cook_hook  # noqa: PLC0415
    return cook_hook.repo_id(root)


def repo_ids(root: Path) -> dict:
    """{"git": "git:…" | None, "path": "path:…", "shallow": bool}, from cook_hook."""
    import cook_hook  # noqa: PLC0415
    return cook_hook.repo_ids(root)


def same_repo(stored, root: Path) -> bool:
    """E4 check (cook_hook): git id or path id matches, or the clone is shallow."""
    import cook_hook  # noqa: PLC0415
    return cook_hook.same_repo(stored, root)


def stored_ids(*holders):
    """The first `repoIds` dict, else the first legacy `repoId` string, else None."""
    for h in holders:
        if isinstance(h, dict) and isinstance(h.get("repoIds"), dict):
            return h["repoIds"]
    for h in holders:
        if isinstance(h, dict) and h.get("repoId"):
            return h["repoId"]
    return None


def leftover_line(r: str, m: dict) -> str | None:
    """R8: files the proof runs left in a part, shown (never deleted)."""
    left = [pjoin(r, f) for f in m.get("leftovers") or []]
    if not left:
        return None
    return (f"running the checks for {label(r)} left behind: {', '.join(left)} "
            "(cook does not delete them; remove them if you do not want them)")


def ids_record(ids: dict) -> dict:
    return {"git": ids.get("git"), "path": ids.get("path")}


def norm_root(r: str) -> str:
    r = r.strip()
    while r.startswith("./"):
        r = r[2:]
    r = r.strip("/")
    return r or "."


def pjoin(r: str, p: str) -> str:
    """A part-relative path as a repo-relative one."""
    return p if r in (".", "") else f"{r}/{p}"


def pabs(repo: Path, r: str) -> Path:
    return repo if r in (".", "") else repo / r


def slug_of(r: str) -> str:
    return "root" if r in (".", "") else r.strip("/").replace("/", "-")


def part_slugs(roots: list[str]) -> dict[str, str]:
    """R3: one slug per part, unique. The root part is `root`; on a collision
    `-2`, `-3`… is added in sorted part-root order (a folder named `root` gets
    `root-2`). The lock records each custom part's file, so readers never
    recompute these."""
    out: dict[str, str] = {}
    taken = {"root"}  # always the root part's, so a folder named root never takes it
    for r in sorted(dict.fromkeys(roots), key=lambda x: (x != ".", x)):
        base = slug_of(r)
        if r == ".":
            out[r] = base
            continue
        s, n = base, 2
        while s in taken:
            s, n = f"{base}-{n}", n + 1
        taken.add(s)
        out[r] = s
    return out


def stack_file(slug: str) -> str:
    return f"{STACKS_REL}/{slug}/stack.json"


def custom_stack_path(r: str) -> str:
    return stack_file(slug_of(r))


def label(r: str) -> str:
    return "the repo root" if r == "." else f"{r}/"


def owning_part(lock: dict, path: str) -> str:
    """The deepest lock part whose root holds `path` ("." when none)."""
    best = "."
    for part in lock.get("parts", []):
        r = str(part.get("root") or ".")
        if r != "." and path.startswith(r + "/") and len(r) > len(best if best != "." else ""):
            best = r
    return best


def find_parts(repo: Path) -> list[dict]:
    det = load_detect()
    parts = det.find_parts(repo) if det is not None else None
    if not parts:
        return [{"root": ".", "markers": [], "workspaceRoot": False}]
    return [dict(p, root=norm_root(str(p.get("root") or "."))) for p in parts]


def parse_parts(values: list[str] | None, stacks: dict) -> dict[str, str]:
    out: dict[str, str] = {}
    opts = "|".join([*stacks, "custom", "skip"])
    for v in values or []:
        if "=" not in v:
            raise Decision(f"--part {v}: expected <folder>=<stack>.", f"Run again with --part <folder>={opts}.")
        r, s = v.split("=", 1)
        r, s = norm_root(r), s.strip()
        if s not in stacks and s not in ("custom", "skip"):
            raise Decision(f"Unknown stack '{s}' in --part {v}.", f"Run again with --part {r}={opts}.")
        out[r] = s
    return out


def add_override_parts(repo: Path, parts: list[dict], overrides: dict[str, str]) -> list[dict]:
    """A `--part` folder detection did not list joins the parts when it exists."""
    roots = {p["root"] for p in parts}
    missing = [r for r in overrides if r not in roots and not (repo / r).is_dir()]
    if missing:
        raise Decision(f"--part names a folder that does not exist: {', '.join(missing)}.",
                       f"Parts found: {', '.join(sorted(roots))}.",
                       "Run again with --part <folder>=<stack>|custom|skip for one of them.")
    extra = [{"root": r, "markers": [], "workspaceRoot": False} for r in overrides if r not in roots]
    if not extra:
        return parts
    return sorted(parts + extra, key=lambda p: (p["root"] != ".", p["root"]))


def is_workspace_root(root: Path) -> bool:
    pkg = read_json(root / "package.json") if (root / "package.json").is_file() else None
    return (bool(isinstance(pkg, dict) and pkg.get("workspaces"))
            or (root / "pnpm-workspace.yaml").exists() or (root / "go.work").exists())


def add_root_part(repo: Path, parts: list[dict], stacks: dict) -> list[dict]:
    """R2: the repo root is a part whenever a cook stack matches it, even with
    no marker file (flat python scripts next to `web/package.json`). A
    workspace root stays out: its packages are the parts."""
    if any(p["root"] == "." for p in parts) or is_workspace_root(repo) or not detect_stacks(repo, stacks):
        return parts
    return [{"root": ".", "markers": [], "workspaceRoot": False}, *parts]


def root_only(args, repo: Path, parts: list[dict], overrides: dict[str, str],
              stacks: dict) -> tuple[str | None, list[str], dict] | None:
    """R1 safety net. The root has a cook stack and every other part would be
    skipped -> the v1.7.0 single-part setup; the skipped parts become notes.
    Returns (stack, notes, {}) for that, None to plan parts, or
    (None, [], proven customs) to plan parts reusing what was proved here."""
    if len(parts) < 2 or parts[0]["root"] != "." or overrides.get(".") in ("custom", "skip"):
        return None
    stack = args.stack or overrides.get(".")
    if not stack and not detect_stacks(repo, stacks):
        return None
    rest = parts[1:]
    for p in rest:  # cheap checks first: anything that will not be skipped
        o = overrides.get(p["root"])
        if (o is not None and o != "skip") or (o is None and detect_stacks(pabs(repo, p["root"]), stacks)):
            return None
    notes, customs = [], {}
    for p in rest:
        r = p["root"]
        if overrides.get(r) == "skip":
            notes.append(f"{label(r)} not set up: skipped with --part")
            continue
        m = build_custom(repo, r)
        if m.get("skipped"):
            notes.append(f"{label(r)} not set up: {m.get('reason') or 'no checks found'}")
            line = leftover_line(r, m)
            if line:
                notes.append(line)
        else:
            customs[r] = m
    return (None, [], customs) if customs else (stack, notes, {})


def choose_parts(repo: Path, parts: list[dict], overrides: dict[str, str], stacks: dict) -> list[tuple[dict, str]]:
    """(part, choice): a stack name, "custom" or "skip". One Decision for every
    part that matches several stacks (a part with no match gets a custom stack, F4)."""
    out, asks = [], []
    for p in parts:
        r = p["root"]
        if r in overrides:
            out.append((p, overrides[r]))
            continue
        found = detect_stacks(pabs(repo, r), stacks)
        if len(found) > 1:
            asks += [f"  {label(r)} matches several stacks ({', '.join(found)}): "
                     f"answer with --part {r}={'|'.join([*found, 'custom', 'skip'])}"]
        out.append((p, found[0] if found else "custom"))
    if asks:
        raise Decision("cook needs a choice for some parts of this repo:", *asks,
                       "Run again with one --part flag per folder above.")
    return out


def resolve_pm(repo: Path, r: str, name: str, manifest: dict, pm: str | None,
               pm_map: dict | None = None) -> str | None:
    """A part's package manager: its own lockfile, then the repo root's
    (workspace monorepos), then --pm. Python parts always use uv."""
    if is_python(name, manifest):
        return None
    if pm_map and pm_map.get(r):
        return pm_map[r]
    try:
        return detect_pm(pabs(repo, r), name, manifest, None)
    except Decision as first:
        if r != ".":
            try:
                return detect_pm(repo, name, manifest, None)
            except Decision:
                pass
        if pm:
            return pm
        raise Decision(f"{label(r)}: {first.lines[0]}",
                       "Run again with --pm npm|pnpm|yarn|bun (it fills only the parts with no lockfile).") from None


def custom_manifest(m: dict, r: str, rid: str, slug: str | None = None, ids: dict | None = None) -> dict:
    """The custom stack file content: the proven manifest, this repo's ids, no
    extras. A slug that got a `-N` suffix (R3) gives the name the same suffix."""
    out = {k: copy.deepcopy(m[k]) for k in CUSTOM_FILE_KEYS if k in m}
    out.setdefault("name", f"custom-{slug_of(r)}")
    base = slug_of(r)
    if slug and slug != base and slug.startswith(base):
        out["name"] += slug[len(base):]
    out.setdefault("version", "1")
    out["source"] = "custom"
    out["repoId"] = rid
    if ids is not None:
        out["repoIds"] = ids_record(ids)
    out["partRoot"] = r
    out.setdefault("language", "unknown")
    out["commands"] = {k: v for k, v in (m.get("commands") or {}).items() if k in CUSTOM_SLOTS and v}
    out.setdefault("fileGlobs", [])
    out.setdefault("protectedFiles", [])
    out.setdefault("proof", {})
    out.setdefault("dropped", [])
    return out


def build_custom(repo: Path, r: str) -> dict:
    """detect + prove (runs each candidate command once). `skipped` when nothing survives."""
    det = load_detect()
    if det is None:
        return {"skipped": True, "reason": "cook_detect.py is missing, so cook cannot build a custom stack "
                                           "(reinstall cook)"}
    return det.prove(repo, det.detect(repo, r))


@dataclass
class PartPlan:
    root: str
    source: str                      # cook | custom | skip
    stack: str | None = None
    plan: Plan | None = None         # cook parts: v1.7.0 plan with the part root as project
    custom: dict | None = None       # custom parts: the stack file to write
    reason: str = ""                 # skipped parts: why
    dropped: list = field(default_factory=list)  # skipped parts: what prove() threw out
    slug: str = ""                   # R3: unique per repo; custom parts' file folder
    leftovers: list = field(default_factory=list)  # R8: files the proof runs left behind

    @property
    def file(self) -> str:
        return stack_file(self.slug or slug_of(self.root))

    def op_path(self, op: dict) -> str:
        """A cook part op's repo-relative path (G7 skills sit at the repo root)."""
        return op["path"] if op.get("repoPath") else pjoin(self.root, op["path"])

    def install_touches(self, repo: Path) -> list[list[str]]:
        """Each install step's touched paths, repo-relative. A workspace part
        with no lockfile of its own changes the repo root's lockfile."""
        out = []
        for step in self.plan.install:
            ts = []
            for t in step["touches"]:
                if (self.root != "." and t in PM_LOCKFILE.values() and not (self.plan.root / t).exists()
                        and (repo / t).exists()):
                    ts.append(t)
                else:
                    ts.append(pjoin(self.root, t))
            out.append(ts)
        return out


@dataclass
class RepoPlan:
    root: Path
    parts: list[PartPlan]
    rid: str
    no_install: bool = False
    ids: dict = field(default_factory=dict)
    kept: list[str] = field(default_factory=list)  # G7: edited skill files update keeps
    hooks: dict | None = None
    report: list[str] = field(default_factory=list)
    backups: list[str] = field(default_factory=list)
    created_dirs: list[str] = field(default_factory=list)

    @property
    def blockers(self) -> list[str]:
        out = []
        for pp in self.parts:
            if pp.source == "cook":
                out += [b for b in pp.plan.blockers if b not in out]
        return out

    def op_paths(self) -> list[str]:
        out = []
        for pp in self.parts:
            if pp.source == "cook":
                out += [pp.op_path(op) for op in pp.plan.ops]
            elif pp.source == "custom":
                out.append(pp.file)
        if self.hooks:
            out.append(SETTINGS)
        return out

    def paths(self) -> list[str]:
        out = self.op_paths()
        if not self.no_install:
            for pp in self.parts:
                if pp.source == "cook":
                    for ts in pp.install_touches(self.root):
                        out.extend(ts)
        out += [COOK_GITIGNORE, LOCK]
        return list(dict.fromkeys(out))


def plan_repo(repo: Path, choices: list[tuple[dict, str]], pm: str | None = None, *,
              no_install: bool = False, pm_map: dict | None = None, keep: dict | None = None,
              owned: dict | None = None, customs: dict | None = None, rid: str | None = None,
              ids: dict | None = None) -> RepoPlan:
    """Plan every part. cook parts reuse plan_setup (part root as the project,
    no hooks); custom parts are detected and proved unless `customs` already
    holds their proven manifest (update reuses the one it showed)."""
    stacks = load_stacks()
    ids = ids or repo_ids(repo)
    rp = RepoPlan(root=repo, parts=[], rid=rid or ids.get("git") or ids.get("path") or repo_id(repo),
                  no_install=no_install, ids=ids)
    slugs = part_slugs([p["root"] for p, _c in choices])
    for p, choice in choices:
        r = p["root"]
        if choice == "skip":
            rp.parts.append(PartPlan(r, "skip", reason="skipped with --part", slug=slugs[r]))
            continue
        if choice == "custom":
            m = (customs or {}).get(r) or build_custom(repo, r)
            if m.get("skipped"):
                rp.parts.append(PartPlan(r, "skip", reason=m.get("reason") or "no checks found",
                                         dropped=list(m.get("dropped") or []), slug=slugs[r],
                                         leftovers=list(m.get("leftovers") or [])))
                continue
            cm = custom_manifest(m, r, rp.rid, slugs[r], rp.ids)
            rp.parts.append(PartPlan(r, "custom", stack=cm["name"], custom=cm, slug=slugs[r],
                                     leftovers=list(m.get("leftovers") or [])))
            continue
        manifest = stacks[choice][1]
        part_pm = resolve_pm(repo, r, choice, manifest, pm, pm_map)
        plan = plan_setup(pabs(repo, r), choice, part_pm, no_install=no_install,
                          keep=(keep or {}).get(r), owned=(owned or {}).get(r), with_hooks=False)
        rp.parts.append(PartPlan(r, "cook", stack=choice, plan=plan, slug=slugs[r]))
    skills_to_repo_root(rp, (keep or {}).get(".") or [])
    rp.hooks = hooks_op(SimpleNamespace(root=repo, report=rp.report))
    # A part's own .cook/ folders go with their files (delete + prune), so not listed.
    rp.created_dirs = [d for d in created_dirs(repo, rp.op_paths()) if COOK_DIR not in Path(d).parts]
    rp.backups = [p for p in rp.paths() if p not in (LOCK, COOK_GITIGNORE)
                  and COOK_DIR not in Path(p).parts and (repo / p).is_file()]
    return rp


SKILLS_REL = ".claude/skills"


def skills_to_repo_root(rp: RepoPlan, keep_root: list[str]) -> None:
    """G7: Claude Code finds skills only in the session folder's
    `.claude/skills/`, and sessions start at the repo root. So a cook part
    below the root puts its skill files there: one copy per file even when
    two parts ship it, and a file already there is left alone (and said so)."""
    claimed = {path for pp in rp.parts if pp.source == "cook" and pp.root == "."
               for path in [op["path"] for op in pp.plan.ops] + pp.plan.keep
               if path.startswith(SKILLS_REL + "/")}
    for pp in rp.parts:
        if pp.source != "cook" or pp.root == ".":
            continue
        ops = []
        for op in pp.plan.ops:
            dest = op["path"]
            if op["kind"] != "create" or not dest.startswith(SKILLS_REL + "/"):
                ops.append(op)
                continue
            if dest in claimed:
                continue  # another part writes it
            claimed.add(dest)
            if dest in keep_root:
                rp.kept.append(dest)  # update: you edited cook's copy
            elif (rp.root / dest).exists():
                rp.report.append(f"kept the existing {dest} at the repo root "
                                 f"(cook's {pp.stack} skill for {label(pp.root)} was not copied)")
            else:
                ops.append(dict(op, repoPath=True))
        pp.plan.ops = ops


def part_view(rp: RepoPlan, pp: PartPlan) -> Plan:
    """A cook part's plan with repo-relative paths, for showing it."""
    v = copy.copy(pp.plan)
    v.ops = [dict(op, path=pp.op_path(op)) for op in pp.plan.ops]
    v.install = [dict(step, touches=ts) for step, ts in zip(pp.plan.install, pp.install_touches(rp.root))]
    v.lint_configs = [pjoin(pp.root, f) for f in pp.plan.lint_configs]
    v.backups = []
    return v


def render_custom(pp: PartPlan) -> list[str]:
    m = pp.custom
    src = ", ".join(m.get("detectedFrom") or []) or "the folder's files"
    out = [f"Part {label(pp.root)}: custom stack {m['name']} ({m.get('language', 'unknown')}), built from {src}"]
    out.append("  Checks kept:")
    proof = m.get("proof") or {}
    for slot in CUSTOM_SLOTS:
        cmd = (m.get("commands") or {}).get(slot)
        if cmd:
            res = proof.get(slot, "not-run" if slot == "test" else "?")
            out.append(f"    {slot}: `{cmd}` - {PROOF_WORDS.get(res, res)}")
    if m.get("dropped"):
        out.append("  Dropped (not saved):")
        for d in m["dropped"]:
            out.append(f"    {d.get('slot', '?')}: `{d.get('command', '')}` - {d.get('reason', '')}")
    out.append("  cook ran these commands once to check them.")
    out.append(f"  Create: {pp.file}")
    if m.get("protectedFiles"):
        out.append(f"  Protect (the agent may not edit): {', '.join(pjoin(pp.root, f) for f in m['protectedFiles'])}")
    out.append("  Note: a custom stack runs these checks only: no cook rules and no security floor for this language.")
    line = leftover_line(pp.root, {"leftovers": pp.leftovers})
    if line:
        out.append(f"  Note: {line}")
    return out


def render_repo(rp: RepoPlan) -> list[str]:
    n = len(rp.parts)
    out = [f"cook setup - {n} part{'s' if n != 1 else ''} in this repo"]
    for b in rp.blockers:
        out.append(f"Blocker: {b}")
    for pp in rp.parts:
        if pp.source == "cook":
            lines = render_plan(part_view(rp, pp), shared=False, where=pp.root)
            lines = [ln for ln in lines if not ln.startswith("Blocker: ")]
            out.append(f"Part {label(pp.root)}: {lines[0]}")
            out += ["  " + ln for ln in lines[1:]]
        elif pp.source == "custom":
            out += render_custom(pp)
        else:
            out.append(f"Part {label(pp.root)}: skipped - {pp.reason}")
            if pp.dropped:
                out.append("  Tried and dropped:")
                out += [f"    {d.get('slot', '?')}: `{d.get('command', '')}` - {d.get('reason', '')}"
                        for d in pp.dropped]
                out.append("  cook ran these commands once to check them.")
            line = leftover_line(pp.root, {"leftovers": pp.leftovers})
            if line:
                out.append(f"  Note: {line}")
    out.append("For the whole repo:")  # not indented under the last part (it may be skipped)
    if rp.hooks:
        out.append(f"  Hooks: {rp.hooks['path']}: {', '.join(rp.hooks['events'])}")
    if rp.backups:
        out.append(f"  Back up to {BACKUP}/: {', '.join(rp.backups)}")
    out.append(f"  Record: {LOCK} (+ {COOK_GITIGNORE})")
    for r in rp.report:
        out.append(f"Note: {r}")
    return out


def repo_json(rp: RepoPlan) -> dict:
    parts = []
    for pp in rp.parts:
        if pp.source == "cook":
            d = plan_json(part_view(rp, pp))
            d.pop("paths", None)
            d.pop("backups", None)
            parts.append({"root": pp.root, "source": "cook", **d})
        elif pp.source == "custom":
            m = pp.custom
            parts.append({"root": pp.root, "source": "custom", "stack": m["name"],
                          "language": m.get("language"), "file": pp.file,
                          "detectedFrom": m.get("detectedFrom"), "commands": m.get("commands"),
                          "proof": m.get("proof"), "dropped": m.get("dropped"),
                          "protectedFiles": m.get("protectedFiles"), "fileGlobs": m.get("fileGlobs"),
                          "leftovers": pp.leftovers})
        else:
            parts.append({"root": pp.root, "source": "skip", "reason": pp.reason, "dropped": pp.dropped,
                          "leftovers": pp.leftovers})
    return {"parts": parts, "hooks": rp.hooks["events"] if rp.hooks else [], "backups": rp.backups,
            "blockers": rp.blockers, "report": rp.report, "createdDirs": rp.created_dirs,
            "repoId": rp.rid, "repoIds": ids_record(rp.ids), "paths": rp.paths()}


def install_label(r: str, cmd: list[str]) -> str:
    c = " ".join(cmd)
    return c if r == "." else f"cd {r} && {c}"


def apply_repo(rp: RepoPlan, *, owned_specs: dict | None = None) -> dict:
    """Do exactly what render_repo showed; write one lock for every part."""
    repo = rp.root
    (repo / COOK_DIR).mkdir(exist_ok=True)
    (repo / COOK_GITIGNORE).write_text("backup/\n", encoding="utf-8")
    backups = backup(repo, rp.backups)
    changes: list[dict] = []
    parts: list[dict] = []
    all_added: list[str] = []
    cmds: list[str] = []
    status_ok, err, seconds, any_install = True, "", 0.0, False

    def change(path, action, inserted=None):
        c = {"path": path, "action": action, "sha256After": None, "backup": backups.get(path)}
        if inserted is not None:
            c["inserted"] = inserted
        changes.append(c)

    for pp in rp.parts:
        if pp.source == "custom":
            path = pp.file
            write_json(repo / path, pp.custom)
            change(path, "created")
            m = pp.custom
            parts.append({"root": pp.root, "stack": m["name"], "stackVersion": "custom", "source": "custom",
                          "customStack": path, "language": m.get("language", "unknown"),
                          "repoId": rp.rid, "repoIds": ids_record(rp.ids), "commands": dict(m.get("commands") or {}),
                          "protectedFiles": list(m.get("protectedFiles") or []),
                          "fileGlobs": list(m.get("fileGlobs") or []),
                          "checkedStacks": sorted(load_stacks())})
            continue
        if pp.source != "cook":
            continue
        plan, r, proot = pp.plan, pp.root, pp.plan.root
        for op in plan.ops:
            path = pp.op_path(op)
            dest = repo / path
            if op["kind"] in ("create", "floor"):
                dest.parent.mkdir(parents=True, exist_ok=True)
                if op.get("content") is not None:
                    dest.write_text(op["content"], encoding="utf-8")
                else:
                    shutil.copyfile(op["src"], dest)
                change(path, "created")
            elif op["kind"] == "append":
                with dest.open("a", encoding="utf-8") as fh:
                    fh.write(op["inserted"])
                change(path, "appended", op["inserted"])
        if get(plan.layer_plan, "actions"):
            layer = load_layer()
            for c in layer.apply(proot, plan.layer_plan) or []:
                c = dict(c)
                local = c["path"]
                c["path"] = pjoin(r, local)
                if r != ".":
                    # cook_layer keeps its backup inside the part; cook keeps one
                    # backup folder at the repo root, already written above.
                    own = proot / BACKUP / local
                    if own.is_file():
                        own.unlink()
                        prune_empty_dirs(proot, own.parent)
                    c["backup"] = backups.get(c["path"])
                elif c.get("backup") is None:
                    c["backup"] = backups.get(c["path"])
                changes.append(c)
        for p in plan.keep:
            change(pjoin(r, p), "created")
        added: list[str] = []
        if plan.install:
            any_install = True
            cmds += [install_label(r, s["cmd"]) for s in plan.install]
        if plan.install and not plan.no_install:
            ok, secs, e = run_install(plan)
            seconds += secs
            for ts in pp.install_touches(repo):
                for t in ts:
                    if (repo / t).exists() and not any(c["path"] == t and c["action"] == "installed" for c in changes):
                        change(t, "installed")
            if ok:
                added = list(plan.packages)
            elif status_ok:
                status_ok, err = False, e
        if not added and plan.no_install:
            added = list((owned_specs or {}).get(r) or [])
        all_added += [a for a in added if a not in all_added]
        protected = list(plan.manifest.get("protectedFiles") or [])
        protected += [f for f in plan.lint_configs if f not in protected]
        parts.append({"root": r, "stack": plan.stack, "stackVersion": plan.manifest.get("version"),
                      "source": "cook", "mode": plan.mode, "packageManager": plan.pm,
                      "commands": plan.commands, "lintSkipped": plan.lint_skipped,
                      "protectedFiles": protected,
                      "fileGlobs": list(plan.manifest.get("fileGlobs") or FALLBACK_GLOBS.get(plan.stack, [])),
                      "packagesAdded": added})
    for p in rp.kept:
        change(p, "created")
    if rp.hooks:
        dest = repo / SETTINGS
        settings = read_json(dest) if dest.exists() else {}
        write_json(dest, merge_hooks(settings, rp.hooks["events"]))
        change(SETTINGS, "hooks")
    for c in changes:
        c["sha256After"] = sha256(repo / c["path"])
    if not any_install:
        install = {"status": "none"}
    elif rp.no_install:
        install = {"status": "skipped", "commands": cmds}
    else:
        install = {"status": "ok" if status_ok else "failed", "commands": cmds}
        if not status_ok:
            install["error"] = err
    lock = {
        "lockVersion": LOCK_VERSION,
        "cookVersion": COOK_VERSION,
        "createdAt": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "repoId": rp.rid,
        "repoIds": ids_record(rp.ids),
        "parts": parts,
        "changes": changes,
        "packagesAdded": all_added,
        "createdDirs": rp.created_dirs,
        "install": install,
    }
    write_json(repo / LOCK, lock)
    return {"lock": lock, "installed": status_ok, "installSeconds": round(seconds, 1), "installError": err}


def setup_choices(args, root: Path) -> tuple[list[tuple[dict, str]] | None, str | None, list[str], dict]:
    """(choices, None, [], customs) for the parts path, or (None, stack, notes, {})
    for the v1.7.0 path (notes: parts the R1 safety net left out)."""
    stacks = load_stacks()
    overrides = parse_parts(getattr(args, "part", None), stacks)
    parts = add_override_parts(root, find_parts(root), overrides)
    parts = add_root_part(root, parts, stacks)
    if len(parts) == 1 and parts[0]["root"] == "." and overrides.get(".") not in ("custom", "skip"):
        stack = args.stack or overrides.get(".")
        if stack or detect_stacks(root, stacks):
            return None, stack, [], {}  # one part at the root with a cook stack: v1.7.0, unchanged
        return [(parts[0], "custom")], None, [], {}
    net = root_only(args, root, parts, overrides, stacks)
    customs = {}
    if net is not None:
        stack, notes, customs = net
        if not customs:
            return None, stack, notes, {}
    if args.stack:
        if len(parts) > 1:
            raise Decision(f"This repo has {len(parts)} parts ({', '.join(label(p['root']) for p in parts)}); "
                           "--stack works only when there is one.",
                           "Pick a stack per part instead: --part <folder>=<stack>|custom|skip (repeat per folder).")
        if args.stack not in stacks:
            raise Decision(f"Unknown stack '{args.stack}'.", f"Run again with --stack {'|'.join(stacks)}.")
        return [(parts[0], args.stack)], None, [], customs
    return choose_parts(root, parts, overrides, stacks), None, [], customs


def nothing_to_set_up(rp: RepoPlan) -> Decision:
    stacks = load_stacks()
    lines = ["No cook stack matches this folder, and cook found no checks to build a custom stack from."
             if len(rp.parts) == 1 and rp.parts[0].root == "." else
             "cook found nothing to check in any part of this repo."]
    lines += [f"  {label(pp.root)}: {pp.reason}" for pp in rp.parts]
    lines += [f"  {n}: {m.get('version', '?')}" for n, (_d, m) in stacks.items()]
    if len(rp.parts) == 1 and rp.parts[0].root == ".":
        lines.append(f"Run again with --stack {'|'.join(stacks)}.")
    else:
        lines.append(f"Run again with --part <folder>={'|'.join(stacks)}.")
    return Decision(*lines)


def setup_parts(args, root: Path, choices: list[tuple[dict, str]], customs: dict | None = None) -> int:
    rp = plan_repo(root, choices, args.pm, no_install=args.no_install, customs=customs)
    if not any(pp.source != "skip" for pp in rp.parts):
        raise nothing_to_set_up(rp)
    lines = render_repo(rp)
    data = repo_json(rp)
    if rp.blockers:
        emit(args, lines + ["", "Blocked: fix the blocker above first. Nothing changed."],
             {"status": "blocked", **data})
        return 2
    if not args.apply:
        emit(args, lines + ["", "Dry run: nothing changed. Run again with --apply to do this."],
             {"status": "plan", **data})
        return 0
    res = apply_repo(rp)
    data = {"status": "applied", **data, "installed": res["installed"], "installSeconds": res["installSeconds"]}
    if not res["installed"]:
        lines.append(f"Install failed after {res['installSeconds']}s; config and hooks are in place. "
                     f"Fix it and rerun the install command.\n{res['installError']}")
        data["installError"] = res["installError"]
    else:
        ran = any(pp.source == "cook" and pp.plan.install for pp in rp.parts) and not rp.no_install
        lines.append(f"Applied.{' Install took ' + str(res['installSeconds']) + 's.' if ran else ''}")
    emit(args, lines, data)
    return 0 if res["installed"] else 1


# ---- status / update for parts


def cook_stack_available(root: Path, part: dict, stacks: dict) -> str | None:
    """F2: a shipped stack that matches a custom part and did not exist (or was
    not offered) when the part was set up. Never switches; status/update say so."""
    checked = set(part.get("checkedStacks") or [])
    new = {n: v for n, v in stacks.items() if n not in checked}
    found = detect_stacks(pabs(root, str(part.get("root") or ".")), new)
    if not found:
        found = [n for n, (_d, m) in new.items() if m.get("language") and m.get("language") == part.get("language")]
    return found[0] if found else None


def f2_line(r: str, name: str) -> str:
    return (f"a cook {name} stack is now available for {label(r)}: switch with "
            f"`cook_stack.py update --part {r}={name}`")


def custom_status(root: Path, lock: dict, part: dict, stacks: dict) -> dict:
    f = root / str(part.get("customStack") or custom_stack_path(str(part.get("root") or ".")))
    fm = read_json(f) if f.is_file() else None
    ok = same_repo(stored_ids(part, lock), root) and (fm is None or same_repo(stored_ids(fm), root))
    r = str(part.get("root") or ".")
    return {"root": r, "stack": part.get("stack"), "source": "custom", "stackVersion": "custom",
            "currentVersion": "custom", "upToDate": True, "language": part.get("language"),
            "repoOk": ok, "commands": dict(part.get("commands") or {}) if ok else {},
            "cookStackAvailable": cook_stack_available(root, part, stacks)}


def _git_missing(stored, cur: dict) -> bool:
    """Matched by path only while this repo now has a git id (R4: setup ran
    before the first commit)."""
    if isinstance(stored, str):
        stored = {"git": stored if stored.startswith("git:") else None,
                  "path": stored if stored.startswith("path:") else None}
    if not isinstance(stored, dict) or not cur.get("git"):
        return False
    return stored.get("git") != cur["git"] and stored.get("path") == cur.get("path")


def git_id_fill(root: Path, lock: dict) -> list[tuple[dict, str | None]]:
    """Every holder of a repo identity (the lock, its custom parts, their stack
    files as (data, path)) that lacks this repo's git id. Empty when nothing to do."""
    customs = [p for p in lock.get("parts", []) if p.get("source") == "custom"]
    if not customs:
        return []
    cur = repo_ids(root)
    holders: list[tuple[dict, str | None]] = [(lock, None)] + [(p, None) for p in customs]
    for p in customs:
        path = str(p.get("customStack") or custom_stack_path(str(p.get("root") or ".")))
        data = read_json(root / path) if (root / path).is_file() else None
        if isinstance(data, dict):
            holders.append((data, path))
    return [(h, path) for h, path in holders if _git_missing(stored_ids(h), cur)]


def apply_git_id_fill(root: Path, lock: dict, todo: list[tuple[dict, str | None]]) -> list[str]:
    """Write this repo's git id next to the path id (the hook never writes).
    A stack file edited since setup is left as it is."""
    cur = ids_record(repo_ids(root))
    warnings = []
    recorded = {c["path"]: c for c in lock.get("changes", [])}
    for h, path in todo:
        if path is not None:
            c = recorded.get(path)
            if c is None or sha256(root / path) != c.get("sha256After"):
                warnings.append(f"{path}: edited since setup; its repo identity was not updated")
                continue
        h["repoIds"] = dict(cur)
        h["repoId"] = cur["git"]
        if path is not None:
            write_json(root / path, h)
            recorded[path]["sha256After"] = sha256(root / path)
    write_json(root / LOCK, lock)
    return warnings


GIT_ID_LINE = ("This repo's custom stacks were set up before its first commit, so they know it only by its "
               "folder. ")


def render_custom_status(p: dict) -> list[str]:
    r = p["root"]
    if not p["repoOk"]:
        out = [f"custom stack at {label(r)}: made for a different repo - run setup again "
               "(`cook_stack.py remove --apply`, then `cook_stack.py setup`). Its checks are not used here."]
    else:
        out = [f"custom stack {p['stack']} at {label(r)} ({p.get('language') or 'unknown'}) - "
               "checks built from this repo's code"]
        out += [f"  {k}: {v}" for k, v in p["commands"].items()]
    if p.get("cookStackAvailable"):
        out.append(f2_line(r, p["cookStackAvailable"]))
    return out


def command_diff(old: dict, new: dict) -> list[str]:
    out = []
    for slot in CUSTOM_SLOTS:
        a, b = old.get(slot), new.get(slot)
        if a == b:
            continue
        if a and b:
            out.append(f"    {slot}: `{a}` -> `{b}`")
        elif b:
            out.append(f"    {slot}: added `{b}`")
        else:
            out.append(f"    {slot}: removed `{a}`")
    return out


def is_v17_lock(lock: dict) -> bool:
    parts = lock.get("parts") or []
    return (len(parts) == 1 and str(parts[0].get("root") or ".") == "."
            and parts[0].get("source", "cook") == "cook")


def update_parts_plan(root: Path, lock: dict, overrides: dict, force: bool) -> dict:
    """Decide per part what update does. Custom parts are re-detected and
    re-proved here (once); the result is reused by preview and apply."""
    stacks = load_stacks()
    roots = [str(p.get("root") or ".") for p in lock.get("parts", [])]
    unknown = [r for r in overrides if r not in roots]
    if unknown:
        raise Decision(f"--part names a folder that is not a part here: {', '.join(unknown)}.",
                       f"Parts: {', '.join(roots)}.")
    choices, customs, head, notes = [], {}, [], []
    changed = force
    for part in lock.get("parts", []):
        r = str(part.get("root") or ".")
        ov = overrides.get(r)
        pseudo = {"root": r}
        if ov == "skip":
            choices.append((pseudo, "skip"))
            head.append(f"  {label(r)}: dropped (--part {r}=skip)")
            changed = True
        elif ov == "custom" or (ov is None and part.get("source") == "custom"):
            new = build_custom(root, r)
            line = leftover_line(r, new)
            if line:
                notes.append(line)
            if new.get("skipped"):
                choices.append((pseudo, "skip"))
                head.append(f"  {label(r)}: custom stack - {new.get('reason') or 'no checks found'}; the part is dropped")
                changed = True
                continue
            customs[r] = new
            choices.append((pseudo, "custom"))
            new_cmds = custom_manifest(new, r, "").get("commands")
            if part.get("source") != "custom":
                head.append(f"  {label(r)}: {part.get('stack')} -> custom stack (built from the code)")
                changed = True
            diff = command_diff(part.get("commands") or {}, new_cmds)
            same = (not diff and list(new.get("fileGlobs") or []) == list(part.get("fileGlobs") or [])
                    and list(new.get("protectedFiles") or []) == list(part.get("protectedFiles") or []))
            if part.get("source") == "custom":
                head.append(f"  {label(r)}: custom stack re-detected and re-proved - "
                            + ("no change" if same else "changed:"))
                head += diff
                if not same:
                    changed = True
            head += [f"    dropped: {d.get('slot')}: `{d.get('command')}` - {d.get('reason')}"
                     for d in new.get("dropped") or []]
            if ov is None:
                avail = cook_stack_available(root, part, stacks)
                if avail:
                    notes.append(f2_line(r, avail))
        else:
            name = ov or part.get("stack")
            if name not in stacks:
                raise Decision(f"{label(r)} uses stack '{name}', which this cook does not ship.",
                               f"Run again with --part {r}={'|'.join([*stacks, 'custom', 'skip'])}.")
            cur = stacks[name][1].get("version")
            choices.append((pseudo, name))
            if part.get("source") == "custom":
                head.append(f"  {label(r)}: custom stack -> cook stack {name} {cur}")
                changed = True
            elif name != part.get("stack"):
                head.append(f"  {label(r)}: {part.get('stack')} -> {name} {cur}")
                changed = True
            elif cur != part.get("stackVersion"):
                head.append(f"  {label(r)}: {name} {part.get('stackVersion')} -> {cur}")
                changed = True
            else:
                head.append(f"  {label(r)}: {name} {cur} (current)")
    return {"choices": choices, "customs": customs, "head": head, "notes": notes, "changed": changed}


def run_update_parts(root: Path, lock: dict, up: dict, *, no_install: bool, rid: str,
                     ids: dict) -> tuple[list[str], dict]:
    """Undo the whole setup, then set every part up again with the choices made."""
    steps = plan_remove(root, lock)
    created = {c["path"] for c in lock.get("changes", []) if c["action"] == "created"}
    warnings = []
    keep: dict[str, list[str]] = {}
    for s in steps:
        if s["kind"] == "leave" and s["path"].startswith(STACKS_REL + "/"):
            s["kind"] = "delete"
            warnings.append(f"{s['path']}: you edited it; update rebuilt it from the code")
        elif s["kind"] == "leave" and s["path"] in created:
            s["kind"] = "keep"
            r = owning_part(lock, s["path"])
            keep.setdefault(r, []).append(s["path"] if r == "." else s["path"][len(r) + 1:])
    warnings = apply_remove(root, [s for s in steps if s["kind"] != "keep"], lock.get("createdDirs")) + warnings
    pm_map, owned, owned_specs = {}, {}, {}
    one = len(lock.get("parts", [])) == 1
    for part in lock.get("parts", []):
        r = str(part.get("root") or ".")
        pm = part.get("packageManager")
        if pm and pm != "uv":
            pm_map[r] = pm
        specs = part.get("packagesAdded")
        if specs is None and one:
            specs = lock.get("packagesAdded")
        owned_specs[r] = list(specs or [])
        owned[r] = {spec_name(s, pm == "uv") for s in owned_specs[r]}
    rp = plan_repo(root, up["choices"], no_install=no_install, pm_map=pm_map, keep=keep, owned=owned,
                   customs=up["customs"], rid=rid, ids=ids)
    res = apply_repo(rp, owned_specs=owned_specs if no_install else None)
    for r, ks in keep.items():
        warnings += [f"{pjoin(r, k)}: you edited cook's copy, so the new stack version of it was not applied"
                     for k in ks]
    return warnings, res


def preview_update_parts(root: Path, lock: dict, up: dict, rid: str, ids: dict) -> tuple[list[str], dict]:
    with tempfile.TemporaryDirectory(prefix="cook-update-") as tmp:
        sim = Path(tmp)
        snapshot(root, lock, sim)
        warnings, res = run_update_parts(sim, lock, up, no_install=True, rid=rid, ids=ids)
        new_lock = res["lock"]
        paths = sorted({c["path"] for c in lock["changes"]} | {c["path"] for c in new_lock["changes"]})
        out = []
        for p in paths:
            if p.startswith(COOK_DIR + "/") and not p.endswith((".yml", ".yaml", ".json", ".toml", ".js")):
                continue
            out += file_diff(root / p, sim / p, p)
        out += file_diff(root / LOCK, sim / LOCK, LOCK, limit=60)
    return out + [f"Warning: {w}" for w in warnings], new_lock


def update_parts(args, root: Path, lock: dict, overrides: dict) -> int:
    st = status_of(root)
    foreign = [p["root"] for p in st["parts"] if p.get("source") == "custom" and not p.get("repoOk")]
    if foreign:
        lines = [f"custom stack at {label(r)}: made for a different repo; cook will not update it. "
                 "Run setup again (`cook_stack.py remove --apply`, then `cook_stack.py setup`)." for r in foreign]
        emit(args, lines, {"status": "refused", "foreign": foreign})
        return 2
    up = update_parts_plan(root, lock, overrides, args.force)
    if not up["changed"]:
        lines = ["cook stack is current; nothing to update (use --force to re-apply)."] + up["head"] + up["notes"]
        data = {"status": "current", "parts": up["head"], "notes": up["notes"]}
        todo = git_id_fill(root, lock)
        if todo and args.apply:
            warnings = apply_git_id_fill(root, lock, todo)
            lines += [GIT_ID_LINE + "Recorded its git identity, so clones of this repo can use them too."]
            lines += [f"Warning: {w}" for w in warnings]
            data["gitIdRecorded"] = True
        elif todo:
            lines += [GIT_ID_LINE + "Run again with --apply to record its git identity, "
                      "so clones of this repo can use them too."]
            data["gitIdMissing"] = True
        emit(args, lines, data)
        return 0
    stacks = load_stacks()
    blockers = []
    if not args.no_install:
        for _p, choice in up["choices"]:
            if choice in stacks:
                blockers += [b for b in tool_blockers(stacks[choice][1]) if b not in blockers]
    if blockers:
        emit(args, [f"Blocker: {b}" for b in blockers] + ["Nothing changed."],
             {"status": "blocked", "blockers": blockers})
        return 2
    ids = repo_ids(root)
    rid = ids.get("git") or ids.get("path") or repo_id(root)
    head = ["cook update (undo the old setup, then set up again):"] + up["head"]
    if not args.no_install and any(c in stacks for _p, c in up["choices"]):
        head.append("Packages are installed again with the new versions.")
    if not args.apply:
        diff, new_lock = preview_update_parts(root, lock, up, rid, ids)
        emit(args, head + up["notes"] + diff + ["", "Dry run: nothing changed. Run again with --apply to do this."],
             {"status": "plan", "parts": up["head"], "notes": up["notes"], "diff": diff, "lock": new_lock})
        return 0
    warnings, res = run_update_parts(root, lock, up, no_install=args.no_install, rid=rid, ids=ids)
    lines = ["Updated:"] + [f"  {label(p['root'])}: {p['stack']} {p['stackVersion']}" for p in res["lock"]["parts"]]
    lines += up["notes"] + [f"Warning: {w}" for w in warnings]
    emit(args, lines, {"status": "applied", "warnings": warnings, "lock": res["lock"]})
    return 0 if res["installed"] else 1


# --------------------------------------------------------------------------
# CLI


def emit(args, lines: list[str], data: dict) -> None:
    if args.json:
        print(json.dumps(data, indent=2))
    else:
        print("\n".join(lines))


def cmd_setup(args, root: Path) -> int:
    lock = read_lock(root)
    if lock is not None:
        msg = "This project is already set up with cook. Use `cook_stack.py status` or `cook_stack.py update`."
        emit(args, [msg], {"status": "already", "message": msg})
        return 0
    marks = heph_markers(root)
    if marks:
        msg = f"Heph already set this project up ({', '.join(marks)}); cook changes nothing (D5)."
        emit(args, [msg], {"status": "heph", "message": msg, "markers": marks})
        return 0
    choices, stack, notes, customs = setup_choices(args, root)
    if choices is not None:
        return setup_parts(args, root, choices, customs)
    plan = plan_setup(root, stack, args.pm, no_install=args.no_install)
    plan.report += notes  # R1: parts left out are a note only
    lines = render_plan(plan)
    data = plan_json(plan)
    if plan.blockers:
        emit(args, lines + ["", "Blocked: fix the blocker above first. Nothing changed."],
             {"status": "blocked", **data})
        return 2
    if not args.apply:
        emit(args, lines + ["", "Dry run: nothing changed. Run again with --apply to do this."],
             {"status": "plan", **data})
        return 0
    res = apply_setup(plan)
    data = {"status": "applied", **data, "installed": res["installed"],
            "installSeconds": res["installSeconds"]}
    if not res["installed"]:
        lines.append(f"Install failed after {res['installSeconds']}s; config and hooks are in place. "
                     f"Fix it and rerun the install command.\n{res['installError']}")
        data["installError"] = res["installError"]
    else:
        lines.append(f"Applied.{' Install took ' + str(res['installSeconds']) + 's.' if plan.install and not plan.no_install else ''}")
    emit(args, lines, data)
    return 0 if res["installed"] else 1


def cmd_status(args, root: Path) -> int:
    st = status_of(root)
    emit(args, render_status(st), st)
    foreign = any(p.get("source") == "custom" and not p.get("repoOk") for p in st.get("parts") or [])
    return 2 if foreign else 0


def cmd_update(args, root: Path) -> int:
    lock = read_lock(root)
    if lock is None:
        emit(args, ["cook stack: not set up here. Run `cook_stack.py setup` first."],
             {"status": "not-set-up"})
        return 2
    overrides = parse_parts(args.part, load_stacks())
    if overrides or not is_v17_lock(lock):
        return update_parts(args, root, lock, overrides)
    st = status_of(root)
    if all(p["upToDate"] for p in st["parts"]) and not args.force:
        emit(args, ["cook stack is current; nothing to update (use --force to re-apply)."],
             {"status": "current"})
        return 0
    blockers = [] if args.no_install else tool_blockers(load_stacks().get(
        lock["parts"][0]["stack"], (None, {}))[1])
    if blockers:
        emit(args, [f"Blocker: {b}" for b in blockers] + ["Nothing changed."],
             {"status": "blocked", "blockers": blockers})
        return 2
    if not args.apply:
        diff, new_lock = preview_update(root, lock)
        part = lock["parts"][0]
        head = [f"cook update {part['stack']} {part.get('stackVersion')} -> "
                f"{new_lock['parts'][0].get('stackVersion')} (undo the old setup, then set up again):"]
        if not args.no_install and part.get("packageManager"):
            head.append("Packages are installed again with the new versions.")
        emit(args, head + diff + ["", "Dry run: nothing changed. Run again with --apply to do this."],
             {"status": "plan", "diff": diff, "lock": new_lock})
        return 0
    warnings, res = run_update(root, lock, no_install=args.no_install)
    lines = [f"Updated to {res['lock']['parts'][0]['stack']} {res['lock']['parts'][0]['stackVersion']}."]
    lines += [f"Warning: {w}" for w in warnings]
    emit(args, lines, {"status": "applied", "warnings": warnings, "lock": res["lock"]})
    return 0 if res["installed"] else 1


def cmd_remove(args, root: Path) -> int:
    lock = read_lock(root)
    if lock is None:
        emit(args, ["cook stack: not set up here; nothing to remove."], {"status": "not-set-up"})
        return 0
    steps = plan_remove(root, lock)
    dirs = list(lock.get("createdDirs") or [])
    reinstall = reinstall_commands(steps)
    lines = render_remove(steps)
    if dirs:
        lines.insert(-1, f"  folders cook created ({', '.join(d + '/' for d in dirs)}): "
                         "delete __pycache__ inside, then the folder if empty")
    if not args.apply:
        emit(args, lines + reinstall_lines(reinstall)
             + ["", "Dry run: nothing changed. Run again with --apply to do this."],
             {"status": "plan", "steps": steps, "createdDirs": dirs, "reinstall": reinstall})
        return 0
    warnings = apply_remove(root, steps, dirs)
    lines += ["Removed."] + [f"Warning: {w}" for w in warnings] + reinstall_lines(reinstall)
    emit(args, lines, {"status": "applied", "steps": steps, "warnings": warnings,
                       "reinstall": reinstall})
    return 0


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="cook_stack.py", description="Set up, check, update or remove a cook stack.")
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name in ("setup", "status", "update", "remove"):
        p = sub.add_parser(name)
        p.add_argument("--project", default=None, help="project folder (default: current folder)")
        p.add_argument("--json", action="store_true")
        if name != "status":
            p.add_argument("--apply", action="store_true")
        if name in ("setup", "update"):
            p.add_argument("--no-install", action="store_true")
            p.add_argument("--part", action="append", default=[], metavar="ROOT=STACK",
                           help="stack for one part folder: a cook stack, custom or skip (repeatable)")
        if name == "setup":
            p.add_argument("--stack")
            p.add_argument("--pm", choices=WEB_PMS)
        if name == "update":
            p.add_argument("--force", action="store_true")
    args = ap.parse_args(argv)
    root = Path(args.project).resolve() if args.project else Path.cwd()
    try:
        return {"setup": cmd_setup, "status": cmd_status, "update": cmd_update,
                "remove": cmd_remove}[args.cmd](args, root)
    except Decision as exc:
        if getattr(args, "json", False):
            print(json.dumps({"status": "decision", "message": exc.lines}, indent=2))
        else:
            print("\n".join(exc.lines))
        return 2
    except CookError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
