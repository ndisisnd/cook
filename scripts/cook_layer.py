#!/usr/bin/env python3
"""cook stack layering (v1.7.0 Phase 3, plan D2).

When a project already has its own tool config, cook does not rewrite it. cook's
config goes into cook-owned files under `.cook/<stack>/`, and the project's config
gets one small, reversible edit that pulls cook's in underneath it:

  tsconfig       "extends": "./.cook/web/tsconfig.base.json"   (cook first, project wins)
  ESLint flat    import cook from './.cook/web/eslint.base.mjs' + `...cook,` first
  Ruff           extend = ".cook/python/ruff.toml" under [tool.ruff]

Every edit is a minimal text insertion, never a re-serialise, so comments and layout
survive and `revert` can put the exact original bytes back. A shape this module
does not recognise is never edited: the exact lines go in the report as a manual
step instead. A different linter already in place (Biome, oxlint, legacy
.eslintrc, flake8, pylint, black) means no second linter: `lint_skipped` is set,
and typecheck and the ast-grep security floor still run. The report also lists,
best effort and without running any tool, where the project is looser than cook
and which cook settings cannot be layered at all.

Interface (used by cook_stack.py; see workspace/update/v1.7.0-build-contract.md):
  plan(project_root, stack_dir, manifest) -> LayerPlan     pure, no writes
  apply(project_root, plan) -> list[dict]                  `changes` entries for the lock
  revert(project_root, change) -> str | None               warning string if it left the file

Usage (debugging)
-----
  cook_layer.py plan [--project DIR] [--stack web|python] [--json]
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import sys
import tomllib
from dataclasses import asdict, dataclass, field
from pathlib import Path

STACKS = Path(__file__).resolve().parent.parent / "stacks"
COOK_DIR = ".cook"
BACKUP = ".cook/backup"

# Base file per layer kind, inside stacks/<name>/layer/. Used when the manifest has
# no `layer` list, or names a base that does not exist in layer/.
DEFAULT_BASE = {
    "tsconfig-extends": "tsconfig.base.json",
    "eslint-flat-spread": "eslint.base.mjs",
    "ruff-extend": "ruff.toml",
}
DEFAULT_LAYER = {
    "web": [
        {"file": "tsconfig.json", "kind": "tsconfig-extends", "base": "tsconfig.base.json"},
        {"file": "eslint.config.*", "kind": "eslint-flat-spread", "base": "eslint.base.mjs"},
    ],
    "python": [{"file": "pyproject.toml", "kind": "ruff-extend", "base": "ruff.toml"}],
}

ESLINT_FLAT = ("eslint.config.js", "eslint.config.mjs", "eslint.config.ts", "eslint.config.mts",
               "eslint.config.cjs", "eslint.config.cts")
ESLINT_LEGACY = (".eslintrc", ".eslintrc.js", ".eslintrc.cjs", ".eslintrc.mjs", ".eslintrc.json",
                 ".eslintrc.yaml", ".eslintrc.yml")
BIOME = ("biome.json", "biome.jsonc")
OXLINT = (".oxlintrc.json", "oxlint.json", "oxlintrc.json")
PRETTIER = (".prettierrc", ".prettierrc.json", ".prettierrc.json5", ".prettierrc.yaml",
            ".prettierrc.yml", ".prettierrc.toml", ".prettierrc.js", ".prettierrc.cjs",
            ".prettierrc.mjs", "prettier.config.js", "prettier.config.cjs", "prettier.config.mjs",
            "prettier.config.ts")
# Prettier formats, it does not lint, and cook's ESLint config has no formatting rules,
# so a Prettier-only project still gets cook's ESLint. Flip this to treat it as a linter.
PRETTIER_COUNTS_AS_LINTER = False
RUFF_FILES = (".ruff.toml", "ruff.toml")      # Ruff's own precedence: .ruff.toml, ruff.toml, pyproject

# Ruff's default rule set; cook's base adds `extend-select` on top of it.
RUFF_DEFAULT_SELECT = ("E4", "E7", "E9", "F")
# tsconfig flags that `strict` turns on; turning any of them off loosens strict.
TS_STRICT_FAMILY = ("noImplicitAny", "strictNullChecks", "strictFunctionTypes", "strictBindCallApply",
                    "strictPropertyInitialization", "noImplicitThis", "alwaysStrict",
                    "useUnknownInCatchVariables", "strictBuiltinIteratorReturn")

WEB_NOT_LAYERED = [
    "Not layered: tsconfig module and emit settings stay the project's (cook's own tsconfig sets "
    "module \"preserve\", noEmit, allowImportingTsExtensions and types [\"vite/client\"]).",
    "Not layered: vitest config (tests do not run in the hooks). cook's vitest.config.ts sets "
    "environment \"jsdom\", globals, restoreMocks and unstubGlobals.",
]
PY_NOT_LAYERED = [
    "Not layered: ty has no `extend`, and `ty check --config-file` replaces the project's ty config "
    "instead of adding to it. cook would set [tool.ty.rules] all = \"error\" (division-by-zero "
    "ignored) and [tool.ty.analysis] strict-generic-narrowing = true.",
    "Not layered: pytest has no `extend` (tests do not run in the hooks). cook would set [tool.pytest] "
    "strict = true, addopts --import-mode=importlib -ra --disable-socket --allow-unix-socket, "
    "filterwarnings = [\"error\"], anyio_mode = \"auto\".",
    "Not layered: `ruff format --check` is left out of the hooks; the project's formatting is its own.",
    "Not layered: the stack's non-security ast-grep rules (.ast-grep/rules); only the security floor runs.",
]


class LayerError(Exception):
    pass


@dataclass
class LayerPlan:
    stack: str
    mode: str = "fresh"                       # "fresh" | "layered"
    actions: list[dict] = field(default_factory=list)
    commands: dict = field(default_factory=dict)
    lint_skipped: bool = False
    report: list[str] = field(default_factory=list)
    # Stack `files[].to` entries that layered mode must not copy into the project
    # (each is either layered here or reported as not layered).
    skip_files: list[str] = field(default_factory=list)

    def to_dict(self) -> dict:
        return asdict(self)


# --------------------------------------------------------------------------
# small helpers


def sha256_bytes(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def read_text(p: Path) -> str | None:
    try:
        return p.read_bytes().decode("utf-8")
    except (OSError, UnicodeDecodeError):
        return None


def newline_of(text: str) -> str:
    return "\r\n" if "\r\n" in text else "\n"


def rel_spec(from_file: Path, target: Path, *, dot: bool) -> str:
    """Path of `target` relative to the folder of `from_file`, posix, optional ./ prefix."""
    r = Path(os.path.relpath(target, from_file.parent)).as_posix()
    if dot and not r.startswith(("./", "../")):
        r = "./" + r
    return r


def _get(obj, key, default=None):
    if isinstance(obj, dict):
        return obj.get(key, default)
    return getattr(obj, key, default)


def detect_pm(root: Path) -> str:
    for name, pm in (("pnpm-lock.yaml", "pnpm"), ("yarn.lock", "yarn"), ("bun.lock", "bun"),
                     ("bun.lockb", "bun"), ("package-lock.json", "npm")):
        if (root / name).is_file():
            return pm
    return "npm"


def read_json_loose(p: Path) -> dict | None:
    text = read_text(p)
    if text is None:
        return None
    try:
        data = parse_jsonc(text)
    except JsonCError:
        return None
    return data if isinstance(data, dict) else None


# --------------------------------------------------------------------------
# JSONC (tsconfig): comments and trailing commas allowed; spans for top-level keys


class JsonCError(ValueError):
    pass


def _skip_ws(t: str, i: int) -> int:
    n = len(t)
    while i < n:
        c = t[i]
        if c in " \t\r\n﻿":
            i += 1
        elif t.startswith("//", i):
            j = t.find("\n", i)
            i = n if j < 0 else j
        elif t.startswith("/*", i):
            j = t.find("*/", i + 2)
            if j < 0:
                raise JsonCError("unclosed comment")
            i = j + 2
        else:
            break
    return i


def _skip_string(t: str, i: int) -> int:
    """t[i] is '"'; return the index just past the closing quote."""
    i += 1
    n = len(t)
    while i < n:
        c = t[i]
        if c == "\\":
            i += 2
            continue
        if c == '"':
            return i + 1
        if c == "\n":
            break
        i += 1
    raise JsonCError("unclosed string")


_SCALAR = re.compile(r"[^\s,\]}/]+")


def _skip_value(t: str, i: int) -> int:
    """Skip one JSONC value starting at t[i]; return the index just past it."""
    i = _skip_ws(t, i)
    if i >= len(t):
        raise JsonCError("value expected")
    c = t[i]
    if c == '"':
        return _skip_string(t, i)
    if c in "{[":
        depth = 0
        n = len(t)
        while i < n:
            i = _skip_ws(t, i)
            if i >= n:
                break
            c = t[i]
            if c == '"':
                i = _skip_string(t, i)
                continue
            if c in "{[":
                depth += 1
            elif c in "}]":
                depth -= 1
                if depth == 0:
                    return i + 1
            i += 1
        raise JsonCError("unclosed bracket")
    m = _SCALAR.match(t, i)
    if not m:
        raise JsonCError(f"unexpected {c!r}")
    return m.end()


def jsonc_top(t: str) -> tuple[int, int, list[tuple[str, int, int, int]]]:
    """Top-level object: (open index, close index, [(key, key_start, value_start, value_end)])."""
    i = _skip_ws(t, 0)
    if i >= len(t) or t[i] != "{":
        raise JsonCError("top level is not an object")
    open_i = i
    i += 1
    members = []
    while True:
        i = _skip_ws(t, i)
        if i >= len(t):
            raise JsonCError("unclosed object")
        if t[i] == "}":
            return open_i, i, members
        if t[i] != '"':
            raise JsonCError("key expected")
        k_end = _skip_string(t, i)
        key = json.loads(t[i:k_end])
        k_start = i
        i = _skip_ws(t, k_end)
        if i >= len(t) or t[i] != ":":
            raise JsonCError("colon expected")
        v_start = _skip_ws(t, i + 1)
        v_end = _skip_value(t, v_start)
        members.append((key, k_start, v_start, v_end))
        i = _skip_ws(t, v_end)
        if i < len(t) and t[i] == ",":
            i += 1


def jsonc_to_json(t: str) -> str:
    """Drop comments and trailing commas, keep everything else."""
    out = []
    i, n = 0, len(t)
    while i < n:
        c = t[i]
        if c == '"':
            j = _skip_string(t, i)
            out.append(t[i:j])
            i = j
        elif t.startswith("//", i) or t.startswith("/*", i):
            i = _skip_ws(t, i)
        elif c == ",":
            j = _skip_ws(t, i + 1)
            if not (j < n and t[j] in "}]"):    # drop trailing commas
                out.append(c)
            i += 1
        elif c == "﻿":
            i += 1
        else:
            out.append(c)
            i += 1
    return "".join(out)


def parse_jsonc(t: str):
    try:
        return json.loads(jsonc_to_json(t))
    except ValueError as exc:
        raise JsonCError(str(exc)) from exc


def _line_indent(t: str, pos: int) -> str:
    start = t.rfind("\n", 0, pos) + 1
    lead = t[start:pos]
    return lead if not lead.strip() else ""


def _layered_action(rel: str, before: str, after: str, inserted: str, undo: list[dict],
                    reason: str) -> dict:
    return {"path": rel, "action": "layered", "inserted": inserted, "content": after,
            "sha256Before": sha256_bytes(before.encode("utf-8")), "undo": undo, "reason": reason}


def edit_tsconfig(text: str, spec: str) -> tuple[str, str, list[dict]] | None:
    """Add `spec` as the first `extends` entry. Returns (new text, inserted, undo), or None if
    it is already there. Raises JsonCError for a shape it will not edit."""
    open_i, _close_i, members = jsonc_top(text)
    q = json.dumps(spec)
    for key, _k0, v0, v1 in members:
        if key != "extends":
            continue
        cur = parse_jsonc(text[v0:v1])
        if cur == spec or (isinstance(cur, list) and spec in cur):
            return None
        if isinstance(cur, str):
            old = text[v0:v1]
            new = f"[{q}, {old}]"
            return text[:v0] + new + text[v1:], new, [{"find": new, "replace": old}]
        if isinstance(cur, list):
            j = _skip_ws(text, v0 + 1)
            ins = q if text[j] == "]" else f"{q}, "
            after = text[:v0 + 1] + ins + text[v0 + 1:]
            return after, ins, [{"find": "[" + ins, "replace": "["}]
        raise JsonCError("extends is neither a string nor an array")
    nl = newline_of(text)
    if not members:
        ins = f'"extends": {q}'
    else:
        first = members[0][1]
        if "\n" in text[open_i + 1:first]:
            indent = _line_indent(text, first) or "  "
            ins = f'{nl}{indent}"extends": {q},'
        else:
            ins = f'"extends": {q}, '
    after = text[:open_i + 1] + ins + text[open_i + 1:]
    return after, ins, [{"find": "{" + ins, "replace": "{"}]


# --------------------------------------------------------------------------
# ESLint flat config: one import + one spread, first in the list

_IMPORT_RE = re.compile(
    r"^[ \t]*import\s[^;]*?\sfrom\s*(['\"])[^'\"\n]+\1[ \t]*;?"
    r"|^[ \t]*import\s*(['\"])[^'\"\n]+\2[ \t]*;?",
    re.M)
_CALL_RE = re.compile(r"([\w$]+(?:\.[\w$]+)*)\s*\(\s*")
_CALLEE_OK = re.compile(r"^(defineConfig|(?:[\w$]+\.)?config)$")


def _array_or_call_open(text: str, pos: int) -> int | None:
    """At `pos` (start of an expression) find where the config list opens: just past `[` for a
    plain array, or past `(`/`([` for defineConfig(...) / tseslint.config(...). None if unknown."""
    if pos < len(text) and text[pos] == "[":
        return pos + 1
    m = _CALL_RE.match(text, pos)
    if not m or not _CALLEE_OK.match(m.group(1)):
        return None
    if m.end() < len(text) and text[m.end()] == "[":
        return m.end() + 1
    return text.index("(", m.start()) + 1


def edit_eslint(text: str, spec: str) -> tuple[str, str, list[dict]] | None:
    """Insert the import and `...cook,` first in the exported list. Returns None if cook is
    already imported; raises LayerError for a shape it will not edit."""
    if spec in text:
        return None
    exports = list(re.finditer(r"^export\s+default\s+", text, re.M))
    if len(exports) != 1:
        raise LayerError("no single `export default` found")
    pos = exports[0].end()
    open_at = _array_or_call_open(text, pos)
    if open_at is None:                       # export default config;  ->  const config = [...]
        m = re.compile(r"([A-Za-z_$][\w$]*)\s*;?[ \t]*$", re.M).match(text, pos)
        if m:
            d = re.search(rf"^\s*(?:const|let|var)\s+{re.escape(m.group(1))}\s*=\s*", text, re.M)
            if d:
                open_at = _array_or_call_open(text, d.end())
    if open_at is None:
        raise LayerError("the exported config is not an array, defineConfig(...) or tseslint.config(...)")

    name = next((c for c in ("cook", "cookBase", "cookLayer") if not re.search(rf"\b{c}\b", text)), None)
    if name is None:
        raise LayerError("names cook, cookBase and cookLayer are all taken")
    nl = newline_of(text)
    imports = list(_IMPORT_RE.finditer(text))
    if imports:
        last = imports[-1]
        quote = "'" if "'" in last.group(0) else '"'
        semi = ";" if last.group(0).rstrip().endswith(";") else ""
        imp_at, imp_text = last.end(), nl + f"import {name} from {quote}{spec}{quote}{semi}"
    else:
        imp_at, imp_text = 0, f"import {name} from '{spec}';{nl}"
    if imp_at > open_at:
        raise LayerError("an import comes after the exported config")

    rest = text[open_at:]
    stripped = rest.lstrip(" \t")
    if stripped.startswith(("\n", "\r\n")):
        k = open_at + (len(rest) - len(stripped))
        nxt = text[k:].lstrip("\r\n")
        line = nxt.split("\n", 1)[0]
        indent = line[:len(line) - len(line.lstrip(" \t"))]
        if line.lstrip().startswith(("]", ")")):
            indent += "  "
        spread = f"{nl}{indent}...{name},"
    elif stripped.startswith(("]", ")")):
        spread = f"...{name}"
    else:
        spread = f"...{name}, "

    after = text[:imp_at] + imp_text + text[imp_at:open_at] + spread + text[open_at:]
    opener = text[open_at - 1]
    undo = [{"find": imp_text, "replace": ""}, {"find": opener + spread, "replace": opener}]
    return after, imp_text.strip() + "\n" + spread.strip(), undo


def eslint_snippet(spec: str) -> str:
    return (f"    import cook from '{spec}';   (with the other imports)\n"
            "    ...cook,   (first entry of the exported config array, so your entries win)")


# --------------------------------------------------------------------------
# Ruff: extend = ".cook/python/ruff.toml"

_RUFF_HEADER = re.compile(r"^\[\s*tool\s*\.\s*ruff\s*\][ \t]*(#[^\n]*)?(\r?\n|$)", re.M)


def edit_ruff(text: str, spec: str, *, pyproject: bool) -> tuple[str, str, list[dict]]:
    nl = newline_of(text)
    line = f'extend = "{spec}"'
    if pyproject:
        m = _RUFF_HEADER.search(text)
        if m:
            at = m.end()
            ins = (line + nl) if m.group(2) else (nl + line + nl)
            undo = [{"find": text[m.start():at] + ins, "replace": text[m.start():at]}]
        else:
            at = len(text)
            lead = "" if not text or text.endswith("\n") else nl
            sep = nl if text.strip() else ""
            ins = f"{lead}{sep}[tool.ruff]{nl}{line}{nl}"
            undo = [{"find": ins, "replace": ""}]
    else:
        m = re.search(r"^\[", text, re.M)
        at = m.start() if m else len(text)
        lead = "" if at == 0 or text[:at].endswith("\n") else nl
        ins = f"{lead}{line}{nl}" + (nl if m else "")
        undo = [{"find": ins, "replace": ""}]
    return text[:at] + ins + text[at:], ins, undo


# --------------------------------------------------------------------------
# detection


def _pkg(root: Path) -> dict:
    return read_json_loose(root / "package.json") or {}


def web_other_linters(root: Path) -> list[str]:
    """Linters that are not flat-config ESLint."""
    pkg = _pkg(root)
    found = []
    if any((root / f).is_file() for f in ESLINT_LEGACY) or "eslintConfig" in pkg:
        found.append("legacy ESLint (.eslintrc)")
    if any((root / f).is_file() for f in BIOME):
        found.append("Biome")
    if any((root / f).is_file() for f in OXLINT):
        found.append("oxlint")
    if PRETTIER_COUNTS_AS_LINTER and (any((root / f).is_file() for f in PRETTIER) or "prettier" in pkg):
        found.append("Prettier")
    return found


def _ini_has(p: Path, section: str) -> bool:
    t = read_text(p) if p.is_file() else None
    return bool(t and re.search(rf"^\[{re.escape(section)}[\].:]", t, re.M))


def py_other_linters(root: Path, pyproject: dict) -> list[str]:
    tool = pyproject.get("tool") if isinstance(pyproject.get("tool"), dict) else {}
    found = []
    if ((root / ".flake8").is_file() or "flake8" in tool
            or any(_ini_has(root / f, "flake8") for f in ("setup.cfg", "tox.ini"))):
        found.append("flake8")
    if (any((root / f).is_file() for f in (".pylintrc", "pylintrc")) or "pylint" in tool
            or _ini_has(root / "setup.cfg", "pylint")):
        found.append("pylint")
    if "black" in tool:
        found.append("black")
    return found


WEB_LINT_CONFIGS = (*ESLINT_FLAT, *ESLINT_LEGACY, ".eslintignore", *BIOME, *OXLINT, ".oxlintignore",
                    *PRETTIER, ".prettierignore")
PY_LINT_CONFIGS = (*RUFF_FILES, ".flake8", ".pylintrc", "pylintrc", ".isort.cfg", "mypy.ini",
                   ".mypy.ini", "pyrightconfig.json")
# Shared ini files count only when they hold a lint/format/type-check section.
PY_INI_LINT_SECTIONS = ("flake8", "pycodestyle", "pydocstyle", "pylint", "isort", "mypy", "tool:isort")
PY_TOOL_LINT_KEYS = ("ruff", "flake8", "pylint", "black", "isort", "mypy", "pyright")


def lint_config_files(root: Path, python: bool) -> list[str]:
    """The project's own lint / format config files at the part root (P3).

    cook protects these in every mode, so the agent cannot loosen a linter that
    cook kept (oxlint, Biome, flake8, ...) any more than cook's own config."""
    root = Path(root)
    names = PY_LINT_CONFIGS if python else WEB_LINT_CONFIGS
    found = [f for f in names if (root / f).is_file()]
    if python:
        found += [f for f in ("setup.cfg", "tox.ini")
                  if any(_ini_has(root / f, s) for s in PY_INI_LINT_SECTIONS)]
        pp = root / "pyproject.toml"
        text = read_text(pp) if pp.is_file() else None
        try:
            tool = (tomllib.loads(text).get("tool") or {}) if text else {}
        except tomllib.TOMLDecodeError:
            tool = {}
        if isinstance(tool, dict) and any(k in tool for k in PY_TOOL_LINT_KEYS):
            found.append("pyproject.toml")
    return found


def py_ruff_config(root: Path, pyproject: dict) -> Path | None:
    for f in RUFF_FILES:
        if (root / f).is_file():
            return root / f
    tool = pyproject.get("tool")
    if isinstance(tool, dict) and "ruff" in tool:
        return root / "pyproject.toml"
    return None


def _ts_solution_refs(data: dict) -> list[str] | None:
    refs = data.get("references")
    if data.get("files") == [] and isinstance(refs, list) and refs:
        return [r.get("path", "") for r in refs if isinstance(r, dict)]
    return None


# --------------------------------------------------------------------------
# plan


def _layer_entries(stack: str, stack_dir: Path, manifest: dict) -> dict[str, dict]:
    out = {}
    for e in manifest.get("layer") or DEFAULT_LAYER.get(stack, []):
        e = dict(e)
        kind = e.get("kind", "")
        base = e.get("base") or DEFAULT_BASE.get(kind, "")
        if not (stack_dir / "layer" / base).is_file() and kind in DEFAULT_BASE:
            base = DEFAULT_BASE[kind]
        if (stack_dir / "layer" / base).is_file():
            e["base"] = base
            out[kind] = e
    return out


def _base_action(stack: str, stack_dir: Path, base: str) -> dict:
    return {"path": f"{COOK_DIR}/{stack}/{base}", "action": "created",
            "content": (stack_dir / "layer" / base).read_text(encoding="utf-8"),
            "reason": f"cook's {base}, which the project config layers on"}


def _floor_commands(stack: str, manifest: dict, run: str) -> dict:
    cmds = manifest.get("commands") or {}
    cfg = f"{COOK_DIR}/{stack}/{(manifest.get('floor') or {}).get('config', 'floor/sgconfig.yml')}"
    return {"floor": cmds.get("floor") or f"{run}ast-grep scan -c {cfg}",
            "floorFile": cmds.get("floorFile") or f"{run}ast-grep scan -c {cfg} {{file}}"}


def _skip_files(manifest: dict) -> list[str]:
    return [f["to"] for f in manifest.get("files", []) if not f["to"].startswith(".claude/")]


def plan(project_root: Path, stack_dir: Path, manifest: dict) -> LayerPlan:
    root = Path(project_root).resolve()
    stack_dir = Path(stack_dir)
    stack = manifest.get("name") or stack_dir.name
    if manifest.get("language") == "python" or stack == "python":
        return _plan_python(root, stack, stack_dir, manifest)
    return _plan_web(root, stack, stack_dir, manifest)


def _plan_web(root: Path, stack: str, stack_dir: Path, manifest: dict) -> LayerPlan:
    lp = LayerPlan(stack=stack)
    cmds = {k: v for k, v in (manifest.get("commands") or {}).items()
            if k in ("typecheck", "lint", "lintFile", "test")}
    flat = next((f for f in ESLINT_FLAT if (root / f).is_file()), None)
    others = web_other_linters(root)
    has_ts = any(root.glob("tsconfig*.json"))
    # Build or test config the project already owns. Fresh mode would copy cook's vitest.config.ts
    # over it (Vitest prefers vitest.config.* and drops vite.config.*'s plugins and aliases).
    pkg = _pkg(root)
    build_cfg = sorted(p.name for pat in ("vite.config.*", "vitest.config.*", "vitest.workspace.*", "jest.config.*")
                       for p in root.glob(pat))
    build_cfg += [f'package.json "{k}"' for k in ("vitest", "jest") if k in pkg]
    if not (flat or others or has_ts or build_cfg):
        lp.mode = "fresh"
        lp.commands = {**cmds, **_floor_commands(stack, manifest, "")}
        return lp
    lp.mode = "layered"
    lp.skip_files = _skip_files(manifest)
    entries = _layer_entries(stack, stack_dir, manifest)
    pm = detect_pm(root)
    scripts = pkg.get("scripts") or {}
    if build_cfg:
        lp.report.append(f"Kept the project's {', '.join(build_cfg)}; cook did not add vitest.config.ts "
                         "(it would replace the project's own build and test settings).")

    # tsconfig
    ts_entry = entries.get("tsconfig-extends")
    loose_ts = sorted(p.name for p in root.glob("tsconfig.*.json") if "node" not in p.name)
    if ts_entry and ((root / "tsconfig.json").is_file() or loose_ts):
        base_path = root / COOK_DIR / stack / ts_entry["base"]
        lp.actions.append(_base_action(stack, stack_dir, ts_entry["base"]))
        base_opts = parse_jsonc((stack_dir / "layer" / ts_entry["base"]).read_text("utf-8")).get(
            "compilerOptions", {})
        targets = ["tsconfig.json"]
        if not (root / "tsconfig.json").is_file():   # e.g. only tsconfig.app.json: check each one
            targets = loose_ts
            cmds["typecheck"] = " && ".join(f"tsc --noEmit -p {t}" for t in loose_ts)
        refs = _ts_solution_refs(read_json_loose(root / "tsconfig.json") or {})
        if refs is not None:                  # solution style (Vite template): layer the app config(s)
            targets = []
            cmds["typecheck"] = "tsc -b"
            for r in refs:
                rp = (root / r).resolve()
                if rp.is_dir():
                    rp = rp / "tsconfig.json"
                if not rp.is_file() or rp.parent != root:
                    lp.report.append(f"tsconfig: reference {r} is not a file at the project root; not layered.")
                elif "node" in rp.name:
                    lp.report.append(f"tsconfig: {rp.name} is for build tooling on Node, not the app; not layered.")
                else:
                    targets.append(rp.name)
        for rel in targets:
            p = root / rel
            spec = rel_spec(p, base_path, dot=True)
            text = read_text(p)
            if text is None:
                lp.report.append(f"Manual step: {rel} is not UTF-8 text; add \"{spec}\" to its \"extends\" yourself.")
                continue
            try:
                res = edit_tsconfig(text, spec)
                if res is not None:
                    after, ins, undo = res
                    ext = parse_jsonc(after).get("extends")
                    if not (ext == spec or (isinstance(ext, list) and ext and ext[0] == spec)):
                        raise JsonCError("the edit did not produce the expected extends")
                    lp.actions.append(_layered_action(rel, text, after, ins, undo,
                                                      "extend cook's tsconfig base; the project's own options win"))
            except JsonCError as exc:
                lp.report.append(f"Manual step: cook could not edit {rel} ({exc}). Add \"{spec}\" as the first "
                                 "entry of its \"extends\".")
                continue
            lp.report += _ts_looser(rel, read_json_loose(p) or {}, base_opts)
    elif ts_entry:
        lp.report.append("No tsconfig: cook did not add TypeScript, so there is no typecheck.")
        cmds.pop("typecheck", None)

    # ESLint
    es_entry = entries.get("eslint-flat-spread")
    if flat and es_entry:
        if others:
            lp.report.append(f"Also found {', '.join(others)}; cook layered the flat ESLint config only.")
        p = root / flat
        spec = rel_spec(p, root / COOK_DIR / stack / es_entry["base"], dot=True)
        lp.actions.append(_base_action(stack, stack_dir, es_entry["base"]))
        text = read_text(p)
        if flat.endswith((".cjs", ".cts")) or text is None:
            lp.report.append(f"Manual step: {flat} is CommonJS or not UTF-8, so cook did not edit it. Add:\n"
                             + eslint_snippet(spec))
        else:
            try:
                res = edit_eslint(text, spec)
                if res is not None:
                    after, ins, undo = res
                    lp.actions.append(_layered_action(flat, text, after, ins, undo,
                                                      "spread cook's ESLint base first; the project's entries win"))
            except LayerError as exc:
                lp.report.append(f"Manual step: {flat} has a shape cook does not edit ({exc}). Add:\n"
                                 + eslint_snippet(spec))
            lp.report += _eslint_looser(flat, text)
    elif others:
        lp.lint_skipped = True
        lp.report.append(f"Found {', '.join(others)}: cook did not add ESLint (no second linter). "
                         "Typecheck and the security floor still run. cook can replace it if you ask.")
        cmds.pop("lint", None)
        cmds.pop("lintFile", None)
        if "lint" in scripts:
            cmds["lint"] = f"{pm} run lint"
        if "Biome" in others:
            cmds.setdefault("lint", "biome lint .")
            cmds["lintFile"] = "biome lint {file}"
        elif "oxlint" in others:
            cmds.setdefault("lint", "oxlint .")
            cmds["lintFile"] = "oxlint {file}"
    elif es_entry:
        # TypeScript or Vitest config but no linter: a flat config that is only cook's.
        name = "eslint.config.js" if pkg.get("type") == "module" else "eslint.config.mjs"
        spec = f"./{COOK_DIR}/{stack}/{es_entry['base']}"
        lp.actions.append(_base_action(stack, stack_dir, es_entry["base"]))
        lp.actions.append({"path": name, "action": "created", "reason": "no ESLint config yet; this one is only cook's",
                           "content": ("// Added by cook. Your own entries go after ...cook and win.\n"
                                       f"import cook from '{spec}';\n\nexport default [\n  ...cook,\n];\n")})
    if "test" in scripts:
        cmds["test"] = f"{pm} run test"
    lp.report += WEB_NOT_LAYERED
    lp.commands = {**cmds, **_floor_commands(stack, manifest, "")}
    return lp


def _ts_looser(rel: str, data: dict, base_opts: dict) -> list[str]:
    opts = data.get("compilerOptions") or {}
    off = [k for k, v in base_opts.items() if v is True and opts.get(k) is False]
    off += [k for k in TS_STRICT_FAMILY if opts.get(k) is False and k not in off]
    out = []
    if off:
        out.append(f"Looser than cook: {rel} turns off {', '.join(off)} (cook: on). The project's value wins.")
    ext = data.get("extends")
    ext = [ext] if isinstance(ext, str) else ext if isinstance(ext, list) else []
    ext = [e for e in ext if COOK_DIR + "/" not in str(e)]
    if ext:
        out.append(f"Note: {rel} also extends {', '.join(map(str, ext))}; those come after cook's base "
                   "and can override it.")
    return out


_ESLINT_OFF = re.compile(r"""['"]([@\w][\w@/-]*)['"]\s*:\s*(?:\[\s*)?(?:'off'|"off"|0)\s*[,}\]\n]""")


def _eslint_looser(rel: str, text: str) -> list[str]:
    names: list[str] = []
    for m in _ESLINT_OFF.finditer(text):
        if m.group(1) not in names:
            names.append(m.group(1))
    if not names:
        return []
    shown = ", ".join(names[:10]) + (f" and {len(names) - 10} more" if len(names) > 10 else "")
    return [f"Looser than cook (maybe): {rel} turns off {shown}. Those stay off even where cook's base "
            "turns them on."]


def _plan_python(root: Path, stack: str, stack_dir: Path, manifest: dict) -> LayerPlan:
    lp = LayerPlan(stack=stack)
    cmds = {k: v for k, v in (manifest.get("commands") or {}).items()
            if k in ("typecheck", "lint", "lintFile", "test")}
    pp_path = root / "pyproject.toml"
    pp_text = read_text(pp_path) if pp_path.is_file() else None
    pyproject: dict = {}
    if pp_text is not None:
        try:
            pyproject = tomllib.loads(pp_text)
        except tomllib.TOMLDecodeError as exc:
            lp.report.append(f"pyproject.toml does not parse ({exc}); cook changed nothing in it.")
            pp_text = None
    others = py_other_linters(root, pyproject)
    ruff_cfg = py_ruff_config(root, pyproject)
    if not pp_path.exists() and not others and not ruff_cfg:
        lp.mode = "fresh"
        lp.commands = {**cmds, **_floor_commands(stack, manifest, "uv run ")}
        return lp
    lp.mode = "layered"
    lp.skip_files = _skip_files(manifest)
    run = "uv run " if pp_path.is_file() else ""
    if not run:
        lp.report.append("No pyproject.toml: the hooks run the tools directly (`uv init` would let them use `uv run`).")
    entry = _layer_entries(stack, stack_dir, manifest).get("ruff-extend")
    tool = pyproject.get("tool") if isinstance(pyproject.get("tool"), dict) else {}

    if ruff_cfg is None and others:
        lp.lint_skipped = True
        lp.report.append(f"Found {', '.join(others)}: cook did not add Ruff (no second linter). "
                         "Typecheck and the security floor still run. cook can replace it if you ask.")
        whole, one = [], []
        if "flake8" in others:
            whole.append(f"{run}flake8 .")
            one.append(f"{run}flake8 {{file}}")
        if "pylint" in others:
            whole.append(f"{run}pylint --recursive=y .")
            one.append(f"{run}pylint {{file}}")
        if "black" in others:
            whole.append(f"{run}black --check .")
            one.append(f"{run}black --check {{file}}")
        cmds["lint"], cmds["lintFile"] = " && ".join(whole), " && ".join(one)
    elif entry and (ruff_cfg or pp_text is not None):
        cfg = ruff_cfg or pp_path
        rel = cfg.relative_to(root).as_posix()
        is_pp = cfg.name == "pyproject.toml"
        spec = rel_spec(cfg, root / COOK_DIR / stack / entry["base"], dot=False)
        lp.actions.append(_base_action(stack, stack_dir, entry["base"]))
        text = pp_text if is_pp else read_text(cfg)
        try:
            data = tomllib.loads(text) if text is not None else None
        except tomllib.TOMLDecodeError:
            data = None
        ruff = ((data or {}).get("tool", {}).get("ruff") if is_pp else data) or {}
        existing = ruff.get("extend")
        if data is None:
            lp.report.append(f"Manual step: cook could not read {rel}; add extend = \"{spec}\" to its Ruff settings.")
        elif existing == spec:
            pass
        elif existing:
            lp.report.append(f"Manual step: {rel} already extends {existing}, and Ruff allows one extend. "
                             f"Set `extend = \"{spec}\"` in {existing} if you want cook's rules too.")
        else:
            after, ins, undo = edit_ruff(text, spec, pyproject=is_pp)
            try:
                got = tomllib.loads(after)
                got = got.get("tool", {}).get("ruff", {}).get("extend") if is_pp else got.get("extend")
            except tomllib.TOMLDecodeError:
                got = None
            if got != spec:
                lp.report.append(f"Manual step: {rel} has a Ruff layout cook does not edit; add "
                                 f"extend = \"{spec}\" under [tool.ruff] yourself.")
            else:
                lp.actions.append(_layered_action(rel, text, after, ins, undo,
                                                  "extend cook's Ruff base; the project's own settings win"))
        if data is not None:
            lp.report += _ruff_looser(rel, ruff, stack_dir / "layer" / entry["base"])
        if others:
            lp.report.append(f"Also found {', '.join(others)}; cook layered Ruff only.")
        cmds["lint"] = f"{run}ruff check ."
        cmds["lintFile"] = f"{run}ruff check {{file}}"

    # Typecheck: keep the project's own checker when it has one.
    if "mypy" in tool or (root / "mypy.ini").is_file() or (root / ".mypy.ini").is_file():
        cmds["typecheck"] = f"{run}mypy ."
        lp.report.append("Found mypy: typecheck runs the project's mypy, not ty.")
    elif "pyright" in tool or (root / "pyrightconfig.json").is_file():
        cmds["typecheck"] = f"{run}pyright"
        lp.report.append("Found pyright: typecheck runs the project's pyright, not ty.")
    elif not run:
        cmds["typecheck"] = "uvx ty check"
    if not run:
        cmds["test"] = "pytest"
    lp.report += PY_NOT_LAYERED
    lp.report += _uv_floor_report(pyproject, stack_dir)
    floor_run = run or "uvx --from 'ast-grep-cli>=0.51.2,<0.52' "
    lp.commands = {**cmds, **_floor_commands(stack, manifest if run else {}, floor_run)}
    return lp


def _ruff_selected(code: str, selected: list[str]) -> bool:
    return any(s == "ALL" or code.startswith(s) for s in selected)


def _ruff_looser(rel: str, ruff: dict, base: Path) -> list[str]:
    lint = ruff.get("lint") if isinstance(ruff.get("lint"), dict) else {}
    out = []
    if "select" in lint or "select" in ruff:
        out.append(f"Looser than cook: {rel} sets Ruff `select`, which replaces cook's rule list "
                   "(cook uses extend-select). Rename it to extend-select to keep cook's rules.")
    try:
        base_lint = tomllib.loads(base.read_text("utf-8")).get("lint", {})
    except (OSError, tomllib.TOMLDecodeError):
        base_lint = {}
    cook_sel = list(RUFF_DEFAULT_SELECT) + list(base_lint.get("extend-select", []))
    cook_ign = set(base_lint.get("ignore", []))
    ignored: list[str] = []
    for src in (lint, ruff):
        for key in ("ignore", "extend-ignore"):
            for code in src.get(key, []) or []:
                if _ruff_selected(code, cook_sel) and code not in cook_ign and code not in ignored:
                    ignored.append(code)
    if ignored:
        more = f" and {len(ignored) - 12} more" if len(ignored) > 12 else ""
        out.append(f"Looser than cook: {rel} ignores Ruff {', '.join(ignored[:12])}{more}, which cook turns on. "
                   "The project's ignore wins.")
    return out


def _dep_names(pyproject: dict) -> set[str]:
    proj = pyproject.get("project") or {}
    specs = list(proj.get("dependencies") or [])
    for group in (pyproject.get("dependency-groups") or {}).values():
        specs += [s for s in group if isinstance(s, str)]
    for group in (proj.get("optional-dependencies") or {}).values():
        specs += list(group)
    return {re.split(r"[\s<>=!~\[;@]", s.strip(), maxsplit=1)[0].lower().replace("_", "-") for s in specs}


def _uv_floor_report(pyproject: dict, stack_dir: Path) -> list[str]:
    """uv's constraint-dependencies cannot be layered; name the ones that matter here."""
    try:
        stack_pp = tomllib.loads((stack_dir / "pyproject.toml").read_text("utf-8"))
    except (OSError, tomllib.TOMLDecodeError):
        return []
    cons = stack_pp.get("tool", {}).get("uv", {}).get("constraint-dependencies", [])
    have = set(((pyproject.get("tool") or {}).get("uv") or {}).get("constraint-dependencies") or [])
    deps = _dep_names(pyproject)
    hits = [c for c in cons if c not in have and re.split(r"[<>=!~]", c, maxsplit=1)[0].lower() in deps]
    msg = ("Not layered: uv has no `extend` for [tool.uv], so cook's dependency security minimums "
           "(constraint-dependencies) and the 7-day exclude-newer cooldown are not applied.")
    return [msg + (f" For packages this project uses, add: {', '.join(hits)}." if hits else "")]


# --------------------------------------------------------------------------
# apply / revert


def apply(project_root: Path, plan) -> list[dict]:
    """Write the plan's layering actions. Every target is checked first, so nothing is
    written when a project file changed since the plan was made."""
    root = Path(project_root).resolve()
    acts = list(_get(plan, "actions") or [])
    for a in acts:
        p = root / a["path"]
        if a["action"] == "layered":
            if not p.is_file() or sha256_bytes(p.read_bytes()) != a["sha256Before"]:
                raise LayerError(f"{a['path']} changed since the plan was made; run setup again")
        elif a["action"] == "created" and p.exists() and not a["path"].startswith(COOK_DIR + "/"):
            raise LayerError(f"{a['path']} appeared since the plan was made; run setup again")
    changes = []
    for a in acts:
        p = root / a["path"]
        new = a["content"].encode("utf-8")
        if a["action"] == "layered":
            bak = root / BACKUP / a["path"]
            if not bak.is_file():
                bak.parent.mkdir(parents=True, exist_ok=True)
                bak.write_bytes(p.read_bytes())
            p.write_bytes(new)
            changes.append({"path": a["path"], "action": "layered", "sha256After": sha256_bytes(new),
                            "backup": f"{BACKUP}/{a['path']}", "inserted": a.get("inserted"),
                            "undo": a.get("undo", [])})
        elif a["action"] == "created":
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_bytes(new)
            changes.append({"path": a["path"], "action": "created", "sha256After": sha256_bytes(new),
                            "backup": None})
    return changes


def revert(project_root: Path, change: dict) -> str | None:
    """Undo one change from apply(). Unchanged since apply: the exact original bytes come back.
    Edited since: cook's inserted text comes out if each piece is still there exactly once;
    otherwise the file is left alone and the warning says what to remove by hand."""
    root = Path(project_root).resolve()
    p = root / change["path"]
    action = change.get("action")
    if not p.is_file():
        return "file is gone; nothing to undo"
    cur = p.read_bytes()
    unchanged = sha256_bytes(cur) == change.get("sha256After")
    if action == "created":
        if unchanged:
            p.unlink()
            return None
        return "edited since cook created it; left as it is"
    if action != "layered":
        return f"not a layering change ({action}); nothing done"
    bak = root / change["backup"] if change.get("backup") else None
    if unchanged and bak and bak.is_file():
        p.write_bytes(bak.read_bytes())
        return None
    try:
        text = cur.decode("utf-8")
    except UnicodeDecodeError:
        text = ""
    undo = change.get("undo") or []
    if not undo or any(text.count(u["find"]) != 1 for u in undo):
        ins = (change.get("inserted") or "").strip()
        return f"edited since setup and cook's lines were changed; left as it is. Remove by hand: {ins}"
    for u in undo:
        text = text.replace(u["find"], u["replace"], 1)
    p.write_bytes(text.encode("utf-8"))
    return None


# --------------------------------------------------------------------------
# CLI (debugging; dry run only)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="cook stack layering (dry run only)")
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("plan")
    p.add_argument("--project", default=".")
    p.add_argument("--stack", default=None)
    p.add_argument("--json", action="store_true")
    args = ap.parse_args(argv)
    root = Path(args.project).resolve()
    name = args.stack or ("python" if (root / "pyproject.toml").is_file() else "web")
    sdir = STACKS / name
    try:
        manifest = json.loads((sdir / "stack.json").read_text("utf-8"))
    except (OSError, ValueError) as exc:
        print(f"cook_layer: cannot read {sdir / 'stack.json'}: {exc}", file=sys.stderr)
        return 1
    lp = plan(root, sdir, manifest)
    if args.json:
        d = lp.to_dict()
        for a in d["actions"]:
            a.pop("content", None)
        print(json.dumps(d, indent=2))
        return 0
    print(f"cook layer {lp.stack}: mode {lp.mode}{', lint skipped' if lp.lint_skipped else ''}")
    for a in lp.actions:
        print(f"  {a['action']:8} {a['path']}  ({a['reason']})")
        if a["action"] == "layered" and a.get("inserted"):
            for ln in a["inserted"].strip().splitlines():
                print(f"           + {ln}")
    for k, v in lp.commands.items():
        print(f"  {k}: {v}")
    for r in lp.report:
        print(f"  - {r}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
