#!/usr/bin/env python3
"""cook stack setup (v1.7.0 Phase 1).

Applies a cook stack (`stacks/<name>/stack.json`) to a project, records every
change in `.cook/stack.lock.json`, and can report, update or undo it. Every
command is a dry run unless `--apply` is given; the dry run lists exactly the
changes apply makes. Stdlib only. Layering into existing configs is delegated to
`cook_layer` (Phase 3); hook entries come from `cook_hook.hook_entries()`
(Phase 2), so the hook command text lives in one place.

Usage
-----
  cook_stack.py setup  [--stack NAME] [--pm npm|pnpm|yarn|bun] [--apply] [--json]
                       [--no-install] [--project DIR]
  cook_stack.py status [--json] [--project DIR]
  cook_stack.py update [--apply] [--json] [--no-install] [--force] [--project DIR]
  cook_stack.py remove [--apply] [--json] [--project DIR]

  --stack       skip detection (needed when the folder is empty or ambiguous).
  --pm          package manager for web stacks when no lockfile names one.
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
from datetime import datetime, timezone
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPTS))
STACKS = SCRIPTS.parent / "stacks"

COOK_VERSION = "1.7.0"
LOCK_VERSION = 1
LOCK = ".cook/stack.lock.json"
COOK_DIR = ".cook"
BACKUP = ".cook/backup"
COOK_GITIGNORE = ".cook/.gitignore"
SETTINGS = ".claude/settings.json"
HOOK_MARKER = "cook_hook.py"
LOCK_COMMANDS = ("typecheck", "lint", "lintFile", "floor", "floorFile", "test")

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
               owned: set[str] | None = None) -> Plan:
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
    for op in (gitignore_op(plan), hooks_op(plan)):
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


def render_plan(plan: Plan) -> list[str]:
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
        out.append(f"Install{tag}: {' '.join(step['cmd'])}")
        if not plan.no_install:
            out.append(f"  changes: {', '.join(step['touches'])}")
    for s in plan.swaps:
        out.append(f"Package swap: {s}")
    if plan.lint_configs:
        out.append(f"Protect (the project's own lint config; the agent may not edit it): "
                   f"{', '.join(plan.lint_configs)}")
    if plan.backups:
        out.append(f"Back up to {BACKUP}/: {', '.join(plan.backups)}")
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
        if path.startswith(COOK_DIR + "/"):
            continue  # .cook/ goes as a whole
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
            steps.append({"path": path, "kind": "strip", "how": "layer", "change": cs[-1]})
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
            msg = layer.revert(root, s["change"]) if layer else "cook_layer.py missing"
            if msg:
                warnings.append(f"{s['path']}: {msg}")
        elif kind == "leave":
            warnings.append(s["note"])
    clean_created_dirs(root, list(dirs or []))
    shutil.rmtree(root / COOK_DIR, ignore_errors=True)
    return warnings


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
    return {"installed": True, "cookVersion": lock.get("cookVersion"), "parts": parts,
            "edited": sorted(set(edited)), "missing": sorted(set(missing)), "hooks": hooks,
            "install": lock.get("install") or {}}


def render_status(st: dict) -> list[str]:
    if not st["installed"]:
        return ["cook stack: not set up here. Run `cook_stack.py setup` to see the plan."]
    out = []
    for p in st["parts"]:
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
    return out


SNAPSHOT_SKIP = {"node_modules", ".venv", ".git", "__pycache__"}


def snapshot(root: Path, lock: dict, dest: Path) -> None:
    """Copy what setup/remove read or write (not the whole tree) into dest."""
    wanted = {c["path"] for c in lock.get("changes", [])}
    for _n, (_d, m) in load_stacks().items():
        wanted |= {f["to"] for f in m.get("files", [])}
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
    plan = plan_setup(root, args.stack, args.pm, no_install=args.no_install)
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
    return 0


def cmd_update(args, root: Path) -> int:
    lock = read_lock(root)
    if lock is None:
        emit(args, ["cook stack: not set up here. Run `cook_stack.py setup` first."],
             {"status": "not-set-up"})
        return 2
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
