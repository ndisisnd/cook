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

v1.9.0 (workspace/update/v1.9.0-build-contract.md, Agent C):
  differences(project_root, stack_dir, manifest) -> list[dict]
      the "looser than cook" findings as structured, ranked items, each with a
      severity (security / correctness / clash / style, see SEVERITY) and a
      stable diffKey "<file>#<setting>". Pure, no writes.
  use_cook(project_root, diff, text=None) -> (new_text, undo)
      switch one difference to cook's value with a minimal text edit. Raises
      LayerError for kinds it cannot change precisely.
  apply_override(project_root, diff) -> dict
      write use_cook's edit; returns a change record revert() undoes.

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


GO_LINT_CONFIGS = (".golangci.yml", ".golangci.yaml", ".golangci.toml", ".golangci.json")
# cook go stack linters a project's own golangci-lint config may leave off (v1.11.0):
# name -> (severity, what it catches). The standard set (errcheck, govet, ineffassign,
# staticcheck, unused) is on unless the config says `default: none`.
GO_COOK_LINTERS = {
    "gosec": ("security", "SQL built from strings, shell commands from input, TLS checks off, weak random"),
    "noctx": ("security", "HTTP and SQL calls with no context, so they cannot time out"),
    "bodyclose": ("correctness", "HTTP response bodies never closed (leaked connections)"),
    "sqlclosecheck": ("correctness", "sql.Rows and sql.Stmt never closed"),
    "rowserrcheck": ("correctness", "rows.Err() never checked after a loop"),
    "errorlint": ("correctness", "errors compared with == instead of errors.Is"),
    "nilerr": ("correctness", "returning nil when an error was found"),
    "nolintlint": ("correctness", "bare //nolint comments with no linter name or reason"),
}
GO_STANDARD = ("errcheck", "govet", "ineffassign", "staticcheck", "unused")


def lint_config_files(root: Path, python: "bool | str") -> list[str]:
    """The project's own lint / format config files at the part root (P3).

    cook protects these in every mode, so the agent cannot loosen a linter that
    cook kept (oxlint, Biome, flake8, ...) any more than cook's own config.
    `python` is True, False (web), "go" (v1.11.0), "rust" (v1.24.0) or "kotlin" (v1.25.0)."""
    root = Path(root)
    if python == "kotlin":
        return []   # the stack protects them by name, in every module
    if python == "rust":
        return []   # the stack protects every Rust config by name; Cargo.toml only its lint tables (cook_hook)
    if python == "go":
        return [f for f in GO_LINT_CONFIGS if (root / f).is_file()]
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
    if manifest.get("language") == "go" or stack == "go":
        return _plan_go(root, stack, stack_dir, manifest)
    if manifest.get("language") == "rust" or stack == "rust":
        return _plan_rust(root, stack, stack_dir, manifest)
    if manifest.get("language") == "kotlin" or stack == "kotlin":
        return _plan_kotlin(root, stack, stack_dir, manifest)
    return _plan_web(root, stack, stack_dir, manifest)


def _golangci_view(text: str) -> tuple[str, set[str], set[str]]:
    """(default set, enabled names, disabled names) from a golangci-lint config, read
    as text: no YAML parser is available, so this is a best-effort scan (v1.11.0).
    A name in a `disable:` list is off; any other mention of a linter name counts as on."""
    m = re.search(r"""^\s*["']?default["']?\s*[:=]\s*["']?(standard|all|none|fast)""", text, re.M)
    default = m.group(1) if m else "standard"
    disabled: set[str] = set()
    for block in re.finditer(r"""^(\s*)["']?disable["']?\s*[:=]\s*(\[[^\]]*\]|\n(?:\1\s+-.*\n?)+)""", text, re.M):
        disabled |= set(re.findall(r"[a-z][a-z0-9]+", block.group(2)))
    names = set(GO_COOK_LINTERS) | set(GO_STANDARD)
    enabled = {n for n in names if re.search(rf"(?<![\w-]){n}(?![\w-])", text)} - disabled
    return default, enabled, disabled


def _plan_go(root: Path, stack: str, stack_dir: Path, manifest: dict,
             diffs: list[dict] | None = None) -> LayerPlan:
    """v1.11.0. golangci-lint reads exactly one config file per run and never merges
    two, so cook cannot layer its config under the project's. A project with its own
    .golangci.* keeps it (and it stays protected); cook lists the linters it leaves
    off and the user adds them by hand. go vet, the floor and go test still run."""
    lp = LayerPlan(stack=stack)
    cmds = {k: v for k, v in (manifest.get("commands") or {}).items()
            if k in ("typecheck", "lint", "lintFile", "test")}
    own = next((f for f in GO_LINT_CONFIGS if (root / f).is_file()), None)
    if own is None:
        lp.mode = "fresh"
        lp.commands = {**cmds, **_floor_commands(stack, manifest, "")}
        return lp
    lp.mode = "layered"
    lp.skip_files = [t for t in _skip_files(manifest) if t.startswith(".golangci.")]
    lp.commands = {**cmds, **_floor_commands(stack, manifest, "")}
    text = read_text(root / own) or ""
    if own.endswith((".toml", ".json")):
        lp.report.append(f"Kept the project's {own}. cook read it as text only, so the list of "
                         "linters it leaves off may be incomplete.")
    if not re.search(r"""^\s*["']?version["']?\s*[:=]\s*["']?2""", text, re.M):
        lp.report.append(f"{own} has no `version: \"2\"` line: golangci-lint v2 will not load it. "
                         "Run `golangci-lint migrate` (it rewrites the file and keeps a backup).")
    default, enabled, disabled = _golangci_view(text)
    missing = [] if default == "all" else [n for n in GO_COOK_LINTERS if n not in enabled]
    if default == "none":
        missing += [n for n in GO_STANDARD if n not in enabled]
    missing += [n for n in GO_STANDARD if n in disabled and n not in missing]
    if missing:
        lp.report.append(f"Kept the project's {own} (golangci-lint cannot combine two configs). It leaves off "
                         f"{', '.join(missing)}. cook's security floor and go vet still run; add those "
                         "linters to its `linters.enable` list to get cook's full lint rules.")
    else:
        lp.report.append(f"Kept the project's {own}; it already turns on every linter cook's config does.")
    if diffs is not None:
        for n in missing:
            sev, what = GO_COOK_LINTERS.get(n, ("correctness", "one of golangci-lint's standard linters"))
            diffs.append(_diff(own, f"linters.{n}", "lint", "golangci-enable", sev, "off", "on", None,
                               f"Your {own} leaves {n} off; cook turns it on ({what}).",
                               f"Add `{n}` under `linters.enable` in {own}. Your other settings stay."))
    return lp


RUST_NEW_LINES = 1000   # above this, cook's strict lints would bury an existing project in findings
RUST_SKIP_DIRS = {"target", "vendor", "node_modules"}
RUST_CONFIG_NAMES = {   # stack file -> other names the same tool reads
    "clippy.toml": (".clippy.toml",),
    "deny.toml": (".deny.toml", ".cargo/deny.toml"),
    ".cargo/config.toml": (".cargo/config",),
}


def _toml_file(p: Path) -> dict:
    try:
        return tomllib.loads(read_text(p) or "")
    except (OSError, tomllib.TOMLDecodeError):
        return {}


def _rust_sources(root: Path) -> list[Path]:
    out = []
    for d, dirs, files in os.walk(root):
        dirs[:] = [x for x in dirs if x not in RUST_SKIP_DIRS and not x.startswith(".")]
        out += [Path(d) / f for f in files if f.endswith(".rs")]
    return out


def rust_members(root: Path) -> list[str]:
    """Folders of the workspace's crates below `root`: `members` globs, plus the path
    dependencies Cargo adds by itself, without `exclude`."""
    ws = _toml_file(root / "Cargo.toml").get("workspace")
    if not isinstance(ws, dict):
        return []
    base = root.resolve()
    out = [str(e).strip("/") for e in ws.get("exclude") or []]
    excluded = lambda rel: any(rel == e or rel.startswith(e + "/") for e in out)  # noqa: E731
    todo = []
    for g in ws.get("members") or []:
        try:
            todo += sorted(root.glob(str(g)))
        except (ValueError, NotImplementedError, IndexError):   # "." or an absolute path
            continue
    todo.append(root)
    found: dict[str, None] = {}
    seen = set()
    while todo:
        d = todo.pop(0).resolve()
        if d in seen or not (d / "Cargo.toml").is_file() or not (d == base or base in d.parents):
            continue
        seen.add(d)
        if d != base:
            rel = d.relative_to(base).as_posix()
            if excluded(rel):
                continue
            found[rel] = None
        toml = _toml_file(d / "Cargo.toml")
        for table in (toml, toml.get("workspace") or {}):
            for key in ("dependencies", "dev-dependencies", "build-dependencies"):
                deps = table.get(key)
                todo += [d / v["path"] for v in (deps.values() if isinstance(deps, dict) else [])
                         if isinstance(v, dict) and isinstance(v.get("path"), str)]
    return sorted(found)


def _append_action(root: Path, rel: str, block: str, reason: str) -> dict | None:
    text = read_text(root / rel)
    if text is None:
        return None
    nl = newline_of(text)
    ins = ("" if text.endswith("\n") or not text else nl) + nl + block.rstrip("\n").replace("\n", nl) + nl
    return _layered_action(rel, text, text + ins, ins, [{"find": ins, "replace": ""}], reason)


def _plan_rust(root: Path, stack: str, stack_dir: Path, manifest: dict,
               diffs: list[dict] | None = None) -> LayerPlan:
    """v1.24.0. Clippy reads its lint levels from Cargo.toml, which the project owns. cook
    adds its table at the end of Cargo.toml only in a new project: strict lints in a large
    existing one report hundreds of old findings. A project's own table is kept."""
    lp = LayerPlan(stack=stack)
    lp.commands = {k: v for k, v in (manifest.get("commands") or {}).items()
                   if k in ("typecheck", "lint", "lintFile", "test")}
    lp.commands.update(_floor_commands(stack, manifest, ""))
    for to, others in RUST_CONFIG_NAMES.items():
        own = next((o for o in others if (root / o).is_file()), None)
        if own and not (root / to).exists():
            lp.skip_files.append(to)
            lp.report.append(f"kept the project's {own}")
    cargo_cfg = next((c for c in (".cargo/config.toml", ".cargo/config") if (root / c).is_file()), None)
    if cargo_cfg and "global-min-publish-age" not in (read_text(root / cargo_cfg) or ""):
        lp.report.append(f"The 7-day wait for new releases was not added, because the project has its own {cargo_cfg}. "
                         "To add it: `global-min-publish-age = \"7 days\"` under `[registry]`.")
    sources = _rust_sources(root)
    nightly = [p for p in sources if "benches" in p.relative_to(root).parts
               and re.search(r"(?m)^#!\[feature\(", read_text(p) or "")]
    if nightly:   # one such file stops the whole run on stable Rust
        for k in ("typecheck", "lint"):
            lp.commands[k] = lp.commands[k].replace("--all-targets", "--lib --bins --tests --examples")
        lp.report.append(f"Benchmarks are left out of the checks: {nightly[0].relative_to(root).as_posix()} "
                         "needs nightly Rust.")
    lp.report.append("Clippy and `cargo test` run this project's build scripts and macros. Do not set cook up in a "
                     "repository you do not trust.")
    lp.report.append("The first Clippy run compiles everything and can take minutes; later runs take seconds.")

    toml = _toml_file(root / "Cargo.toml")
    if not toml:
        lp.report.append("Cargo.toml could not be read, so cook's lints were not added.")
        return _rust_mode(lp)
    entry = _layer_entries(stack, stack_dir, manifest).get("cargo-lints")
    base = (stack_dir / "layer" / entry["base"]).read_text(encoding="utf-8") if entry else ""
    cook_lints = tomllib.loads(base).get("lints") or {}
    shared = (toml.get("workspace") or {}).get("lints")
    own = shared if isinstance(shared, dict) else toml.get("lints")
    if isinstance(own, dict) and own:
        _rust_compare(lp, own, cook_lints, "workspace.lints" if own is shared else "lints", diffs)
        return _rust_mode(lp)
    members = rust_members(root)
    with_own = [m for m in members if _toml_file(root / m / "Cargo.toml").get("lints")]
    if with_own:
        lp.report.append(f"Kept the lint tables in {', '.join(with_own[:3])}; cook's lints were not added.")
        return _rust_mode(lp)
    if not manifest.get("lintsAdded"):
        lines = sum((read_text(p) or "").count("\n") for p in sources)
        if lines > RUST_NEW_LINES:
            lp.report.append(f"cook's strict lints were not added: this project already has {lines:,} lines of Rust, and "
                             "they would report many old findings at once. Clippy's own defaults still run. To add "
                             f"them yourself, copy the tables in cook's stacks/{stack}/layer/{entry['base']}.")
            return _rust_mode(lp)
    why = "cook's Clippy lints, at the end of the file"
    if "workspace" in toml:
        acts = [("Cargo.toml", base.replace("[lints.", "[workspace.lints.")
                 + ("\n[lints]\nworkspace = true\n" if "package" in toml else ""), why)]
        acts += [(f"{m}/Cargo.toml", "[lints]\nworkspace = true\n", "use the workspace's lints") for m in members]
    else:
        acts = [("Cargo.toml", base, why)]
    for rel, block, reason in acts:
        a = _append_action(root, rel, block, reason)
        if a is None:
            lp.report.append(f"{rel} is not UTF-8 text; cook's lints were not added there.")
        else:
            lp.actions.append(a)
    return _rust_mode(lp)


KOTLIN_NEW_LINES = 1000   # above this, a first ktlint run reports old formatting in every file an agent opens


def _plan_kotlin(root: Path, stack: str, stack_dir: Path, manifest: dict) -> LayerPlan:
    """v1.25.0. The commands come from the project's own build: Android Lint, and ktlint, ktfmt,
    Spotless or detekt when a plugin is there. cook adds no Gradle plugin. ktlint per edit only in
    a new project, or where .editorconfig already holds ktlint settings: a plugin pins its own
    ktlint version, and the one on PATH would disagree with it."""
    import cook_detect  # noqa: PLC0415
    lp = LayerPlan(stack=stack, mode="fresh")
    g = "./gradlew" if (root / "gradlew").is_file() else "gradle"
    compile_task, checks, tests = cook_detect.gradle_tasks(root)
    lp.commands = dict(_floor_commands(stack, manifest, ""))
    if compile_task:
        lp.commands["typecheck"] = f"{g} {compile_task} --continue"
    if checks:
        lp.commands["lint"] = f"{g} {' '.join(checks)} --continue"
    lp.commands["test"] = f"{g} {' '.join(tests)}"

    own = read_text(root / ".editorconfig") if (root / ".editorconfig").is_file() else None
    formatter = [t for t in checks if t in ("ktlintCheck", "ktfmtCheck", "spotlessCheck")]
    lines = 0
    for p in cook_detect.kotlin_sources(root):
        lines += (read_text(p) or "").count("\n")
        if lines > KOTLIN_NEW_LINES:
            break
    new = lines <= KOTLIN_NEW_LINES
    want = not formatter and ("ktlint_" in own if own is not None else new)
    state = manifest.get("ktlint") or "ok"
    if want and state == "ok":
        lp.commands["lintFile"] = manifest["commands"]["lintFile"]
    elif want and state == "broken":
        lp.report.append("ktlint is installed but fails on a correct file, so formatting is not checked after edits. ktlint "
                         "2.0.0's Mac program without Java has this fault; `brew install ktlint` installs one that works.")
    elif want:
        lp.report.append("ktlint is not installed, so formatting is not checked after edits. Optional: `brew install "
                         "ktlint`, then run setup again.")
    elif formatter:
        lp.report.append(f"Formatting is checked at the end of a turn by the project's own {formatter[0]}, not after each edit.")
    elif own is not None:
        lp.report.append("ktlint does not run after edits, because the project's .editorconfig has no ktlint settings. To "
                         "turn it on, add `ktlint_code_style = ktlint_official` under `[*.{kt,kts}]`.")
    else:
        lp.report.append(f"ktlint does not run after edits: this project already has over {KOTLIN_NEW_LINES:,} lines of "
                         "Kotlin, and it would report old formatting in every file. To turn it on, add an .editorconfig "
                         "with `ktlint_code_style = ktlint_official` under `[*.{kt,kts}]`.")
    if own is not None or "lintFile" not in lp.commands:
        lp.skip_files.append(".editorconfig")
        lp.mode = "layered"
    lp.report.append("Gradle runs this project's build scripts, also when setup tries the commands. Do not set cook up in a "
                     "repository you do not trust.")
    lp.report.append("The first Gradle run downloads and compiles everything and can take minutes; later runs take seconds.")
    return lp


def _rust_mode(lp: LayerPlan) -> LayerPlan:
    lp.mode = "layered" if lp.actions or lp.skip_files or any(r.startswith("Kept ") for r in lp.report) else "fresh"
    return lp


def _rust_compare(lp: LayerPlan, own: dict, cook: dict, table: str, diffs: list[dict] | None) -> None:
    def level(tool: str, name: str) -> str | None:
        v = (own.get(tool) or {}).get(name)
        return v.get("level") if isinstance(v, dict) else v if isinstance(v, str) else None

    absent = []
    for tool, lints in cook.items():
        for name, want in lints.items():
            have = level(tool, name)
            if have is None:
                absent.append(name)
            elif have == "allow":
                want = want if isinstance(want, str) else want["level"]
                if diffs is not None:
                    diffs.append(_diff("Cargo.toml", f"{table}.{tool}.{name}", "lint", "cargo-lint",
                                       "security" if name == "unsafe_code" else "correctness", "allow", want, None,
                                       f"Your Cargo.toml switches {name} off; cook sets it to {want}.",
                                       f"Set `{name} = \"{want}\"` under `[{table}.{tool}]`. Your other settings stay."))
    lp.report.append(f"Kept the project's [{table}] in Cargo.toml."
                     + (f" It does not mention {', '.join(absent)}; add the ones you want." if absent else
                        " It already covers every lint cook uses."))


def _plan_web(root: Path, stack: str, stack_dir: Path, manifest: dict,
              diffs: list[dict] | None = None) -> LayerPlan:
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
            if diffs is not None:
                diffs += _ts_diffs(rel, text, read_json_loose(p) or {}, base_opts)
    elif ts_entry:
        lp.report.append("No tsconfig: cook did not add TypeScript, so there is no typecheck.")
        cmds.pop("typecheck", None)

    # ESLint
    es_entry = entries.get("eslint-flat-spread")
    if flat and es_entry:
        if others:
            lp.report.append(f"Also found {', '.join(others)}; cook layered the flat ESLint config only.")
            if diffs is not None:
                diffs += _clash_diffs(root, others, "ESLint", flat)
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
            if diffs is not None:
                diffs += _eslint_diffs(flat, text)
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


def _plan_python(root: Path, stack: str, stack_dir: Path, manifest: dict,
                 diffs: list[dict] | None = None) -> LayerPlan:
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
            if diffs is not None:
                diffs += _ruff_diffs(rel, text, ruff, stack_dir / "layer" / entry["base"], is_pp)
        if others:
            lp.report.append(f"Also found {', '.join(others)}; cook layered Ruff only.")
            if diffs is not None:
                diffs += _clash_diffs(root, others, "Ruff", rel)
        cmds["lint"] = f"{run}ruff check ."
        cmds["lintFile"] = f"{run}ruff check {{file}}"

    # Typecheck: keep the project's own checker when it has one.
    if ("mypy" in tool or (root / "mypy.ini").is_file() or (root / ".mypy.ini").is_file()
            or _ini_has(root / "setup.cfg", "mypy")):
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
    ignored = _ruff_ignored(ruff, base)
    if ignored:
        more = f" and {len(ignored) - 12} more" if len(ignored) > 12 else ""
        out.append(f"Looser than cook: {rel} ignores Ruff {', '.join(ignored[:12])}{more}, which cook turns on. "
                   "The project's ignore wins.")
    return out


def _ruff_ignored(ruff: dict, base: Path) -> list[str]:
    """Codes the project's Ruff config ignores that cook's base turns on."""
    lint = ruff.get("lint") if isinstance(ruff.get("lint"), dict) else {}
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
    return ignored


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
# differences (v1.9.0): the "looser than cook" findings as structured, ranked items

SEVERITY_ORDER = ("security", "correctness", "clash", "style")

# Severity is data. A setting no entry matches is "style": listed in the report, never asked.
SEVERITY = {
    # Ruff: (full-match pattern on the ignored code, severity); first match wins.
    "ruff": (
        (r"S\d*", "security"),        # flake8-bandit: S608 SQL injection, S602 shell=True, S301 pickle...
        (r"TID251", "security"),      # banned-api: cook bans pickle and python-jose through it
        (r"F\d*", "correctness"),     # Pyflakes
        (r"E9\d*", "correctness"),    # syntax and IO errors
        (r"B\d*", "correctness"),     # flake8-bugbear
        (r"PLE\d*", "correctness"),   # Pylint errors
    ),
    "eslint": {
        "security": (
            "no-eval", "no-implied-eval", "no-new-func", "no-script-url",
            "@typescript-eslint/no-implied-eval", "react/no-danger", "react/jsx-no-script-url",
            "react/jsx-no-target-blank", "@eslint-react/dom/no-dangerously-set-innerhtml",
            "@eslint-react/dom/no-dangerously-set-innerhtml-with-children", "@eslint-react/dom/no-script-url",
            "@eslint-react/dom/no-unsafe-target-blank", "@eslint-react/dom/no-unsafe-iframe-sandbox",
        ),
        "correctness": (
            "@typescript-eslint/no-explicit-any", "@typescript-eslint/no-floating-promises",
            "@typescript-eslint/no-misused-promises", "@typescript-eslint/switch-exhaustiveness-check",
            "react-hooks/rules-of-hooks",
        ),
    },
    "tsconfig": {
        "correctness": ("strict", *TS_STRICT_FAMILY, "noUncheckedIndexedAccess"),
    },
}

# Plain names for the settings a user is most likely to meet in an ask.
SETTING_NAMES = {
    "S": "all security rules", "S101": "assert", "S105": "hardcoded password", "S106": "hardcoded password",
    "S301": "pickle", "S307": "eval", "S310": "URL open", "S324": "weak hash", "S501": "TLS check off",
    "S506": "unsafe YAML load", "S602": "shell=True", "S603": "subprocess input", "S604": "shell=True",
    "S605": "shell command", "S608": "SQL injection", "S113": "request without timeout",
    "TID251": "banned imports", "F": "Pyflakes", "B": "bugbear", "E9": "syntax errors",
    "no-eval": "eval", "no-implied-eval": "eval in strings", "no-new-func": "new Function",
    "no-script-url": "javascript: URLs", "react/no-danger": "dangerouslySetInnerHTML",
    "@eslint-react/dom/no-dangerously-set-innerhtml": "dangerouslySetInnerHTML",
    "@typescript-eslint/no-explicit-any": "any allowed",
    "@typescript-eslint/no-floating-promises": "unhandled promises",
    "strict": "strict type checks", "noUncheckedIndexedAccess": "index access may be undefined",
    "strictNullChecks": "null checks", "noImplicitAny": "implicit any",
}

# Settings a shipped floor rule still covers when the user turns the linter rule off.
FLOOR_COVERS = {
    "no-eval": "no-eval", "no-implied-eval": "no-eval", "@typescript-eslint/no-implied-eval": "no-eval",
    "no-new-func": "no-new-function", "no-script-url": "javascript-url",
    "react/jsx-no-script-url": "javascript-url", "@eslint-react/dom/no-script-url": "javascript-url",
    "react/no-danger": "dangerous-html-unsanitised",
    "@eslint-react/dom/no-dangerously-set-innerhtml": "dangerous-html-unsanitised",
    "S602": "subprocess-shell-true", "S604": "subprocess-shell-true",
    "S301": "unsafe-deserialisation", "S506": "unsafe-deserialisation",
}

USE_COOK_KINDS = ("tsconfig-option", "ruff-ignore", "eslint-off")

# Config file per other tool, for clash items (first that exists wins).
CLASH_FILES = {
    "legacy ESLint (.eslintrc)": ("eslintrc", (*ESLINT_LEGACY, "package.json"), "lint"),
    "Biome": ("biome", BIOME, "lint"),
    "oxlint": ("oxlint", OXLINT, "lint"),
    "Prettier": ("prettier", (*PRETTIER, "package.json"), "format"),
    "flake8": ("flake8", (".flake8", "setup.cfg", "tox.ini", "pyproject.toml"), "lint"),
    "pylint": ("pylint", (".pylintrc", "pylintrc", "setup.cfg", "pyproject.toml"), "lint"),
    "black": ("black", ("pyproject.toml",), "format"),
}


def severity_of(tool: str, setting: str) -> str:
    """Severity of one loosened setting: tool is "ruff", "eslint" or "tsconfig"."""
    table = SEVERITY.get(tool)
    if tool == "ruff":
        return next((sev for pat, sev in table if re.fullmatch(pat, setting)), "style")
    for sev in SEVERITY_ORDER:
        if setting in (table or {}).get(sev, ()):
            return sev
    return "style"


def _named(setting: str) -> str:
    name = SETTING_NAMES.get(setting)
    return f" ({name})" if name else ""


def _line_at(text: str, pos: int) -> int:
    return text.count("\n", 0, pos) + 1


def _diff(file: str, setting: str, piece: str, kind: str, severity: str, yours: str, cook: str,
          line: int | None, text: str, trade: str) -> dict:
    return {"diffKey": f"{file}#{setting}", "piece": piece, "severity": severity, "setting": setting,
            "yours": yours, "cook": cook, "file": file, "line": line, "text": text, "trade": trade,
            "useCook": False, "kind": kind}


def _ts_option_span(text: str, key: str) -> tuple[int, int, int] | None:
    """(key start, value start, value end) of compilerOptions.<key> (the last one), or None."""
    _o, _c, members = jsonc_top(text)
    for name, _k0, v0, v1 in reversed(members):
        if name == "compilerOptions" and text[v0] == "{":
            _io, _ic, inner = jsonc_top(text[v0:v1])
            for k, k0, iv0, iv1 in reversed(inner):
                if k == key:
                    return v0 + k0, v0 + iv0, v0 + iv1
            return None
    return None


def _ts_diffs(rel: str, text: str, data: dict, base_opts: dict) -> list[dict]:
    opts = data.get("compilerOptions") or {}
    off = [k for k, v in base_opts.items() if v is True and opts.get(k) is False]
    off += [k for k in TS_STRICT_FAMILY if opts.get(k) is False and k not in off]
    out = []
    for k in off:
        try:
            span = _ts_option_span(text, k)
        except JsonCError:
            span = None
        out.append(_diff(
            rel, k, "types", "tsconfig-option", severity_of("tsconfig", k), "false", "true",
            _line_at(text, span[0]) if span else None,
            f"your {rel} turns off {k}{_named(k)}. cook recommends on.",
            f"Switching sets \"{k}\": true in {rel}. tsc then reports what it catches in the existing code; "
            "your other options stay."))
    return out


def _eslint_diffs(rel: str, text: str) -> list[dict]:
    out, seen = [], set()
    for m in _ESLINT_OFF.finditer(text):
        name = m.group(1)
        if name in seen:
            continue
        seen.add(name)
        out.append(_diff(
            rel, name, "lint", "eslint-off", severity_of("eslint", name), "off", "on",
            _line_at(text, m.start()),
            f"your {rel} turns off {name}{_named(name)}. cook recommends on.",
            f"Switching adds one entry at the end of {rel}: {{ rules: {{ '{name}': 'error' }} }}. "
            "The rule is then on for every file, after your other entries."))
    return out


# TOML arrays (Ruff config), read as text so an edit can remove one entry exactly.

_TOML_KEY = re.compile(r"""[ \t]*((?:[A-Za-z0-9_-]+|"[^"\n]*"|'[^'\n]*')"""
                       r"""(?:[ \t]*\.[ \t]*(?:[A-Za-z0-9_-]+|"[^"\n]*"|'[^'\n]*'))*)[ \t]*=[ \t]*""")
_TOML_HEADER = re.compile(r"[ \t]*\[(?!\[)([^\]\n]*)\][ \t]*(#.*)?$")


def _toml_parts(dotted: str) -> tuple[str, ...]:
    return tuple(s.strip().strip("\"'") for s in re.findall(r"""\s*(?:"[^"]*"|'[^']*'|[^.]+)\s*""", dotted)
                 if s.strip())


def _toml_scan_array(t: str, i: int) -> tuple[int, list[tuple[str, int, int]]]:
    """t[i] is '['. Returns (index of the matching ']', [(string value, start, end)] at depth 1)."""
    depth, n, toks = 0, len(t), []
    while i < n:
        c = t[i]
        if c == "#":
            j = t.find("\n", i)
            i = n if j < 0 else j
            continue
        if c in "\"'":
            j = i + 1
            while j < n and t[j] != c and t[j] != "\n":
                j += 2 if (c == '"' and t[j] == "\\") else 1
            if j >= n or t[j] != c:
                raise LayerError("unclosed string in a TOML array")
            if depth == 1:
                raw = t[i:j + 1]
                toks.append((json.loads(raw) if c == '"' else raw[1:-1], i, j + 1))
            i = j + 1
            continue
        if c == "[":
            depth += 1
        elif c == "]":
            depth -= 1
            if depth == 0:
                return i, toks
        i += 1
    raise LayerError("unclosed TOML array")


def _toml_arrays(t: str) -> list[tuple[tuple[str, ...], int, int, list[tuple[str, int, int]]]]:
    """Every array-valued key: (full dotted key, key start, closing ']', string entries)."""
    out = []
    table: tuple[str, ...] | None = ()
    i, n = 0, len(t)
    while i < n:
        end = t.find("\n", i)
        end = n if end < 0 else end
        line = t[i:end]
        h = _TOML_HEADER.match(line)
        if line.lstrip().startswith("[["):
            table = None
        elif h:
            table = _toml_parts(h.group(1))
        else:
            m = _TOML_KEY.match(line)
            if m and table is not None and i + m.end() < n and t[i + m.end()] == "[":
                close, toks = _toml_scan_array(t, i + m.end())
                out.append((table + _toml_parts(m.group(1)), i + m.start(1), close, toks))
                j = t.find("\n", close)
                i = n if j < 0 else j + 1
                continue
        i = end + 1
    return out


def _ruff_keys(is_pp: bool, *names: str) -> set[tuple[str, ...]]:
    pre = ("tool", "ruff") if is_pp else ()
    return {pre + (k,) for k in names} | {pre + ("lint", k) for k in names}


def _ruff_diffs(rel: str, text: str, ruff: dict, base: Path, is_pp: bool) -> list[dict]:
    lint = ruff.get("lint") if isinstance(ruff.get("lint"), dict) else {}
    try:
        arrays = _toml_arrays(text)
    except LayerError:
        arrays = []
    out = []
    if "select" in lint or "select" in ruff:
        sel = list(lint.get("select") or []) + list(ruff.get("select") or [])
        keys = _ruff_keys(is_pp, "select")
        line = next((_line_at(text, k0) for key, k0, _c, _t in arrays if key in keys), None)
        covers_s = any(s == "ALL" or re.fullmatch(r"S\d*", str(s)) for s in sel)
        out.append(_diff(
            rel, "select", "lint", "ruff-select", "correctness" if covers_s else "security",
            "select", "extend-select", line,
            f"your {rel} sets Ruff `select`, which replaces cook's rule list"
            + ("" if covers_s else ", security rules (S) included") + ". cook recommends extend-select.",
            "Switching renames select to extend-select, so cook's rules run as well as yours; Ruff may then "
            "report more in the existing code."))
    keys = _ruff_keys(is_pp, "ignore", "extend-ignore")
    for code in _ruff_ignored(ruff, base):
        line = next((_line_at(text, s) for key, _k0, _c, toks in arrays if key in keys
                     for v, s, _e in toks if v == code), None)
        out.append(_diff(
            rel, code, "lint", "ruff-ignore", severity_of("ruff", code), "ignored", "on", line,
            f"your {rel} ignores Ruff {code}{_named(code)}. cook recommends on.",
            f"Switching removes \"{code}\" from the ignore list in {rel}; Ruff then reports {code} in the "
            "existing code. Your other settings stay."))
    return out


def _clash_diffs(root: Path, others: list[str], cook_tool: str, cook_file: str) -> list[dict]:
    out = []
    for name in others:
        slug, files, piece = CLASH_FILES.get(name, (re.sub(r"\W+", "-", name.lower()).strip("-"), (), "lint"))
        found = next((f for f in files if (root / f).is_file()), None) or cook_file
        out.append(_diff(
            found, slug, piece, "clash", "clash", name, cook_tool, None,
            f"you also run {name} ({found}) next to {cook_tool} ({cook_file}): two tools check the same files "
            "and can disagree.",
            f"cook keeps both. To use only {cook_tool}, remove {name}'s config yourself; cook never deletes "
            "your tools."))
    return out


def _format_clash(root: Path) -> list[dict]:
    prettier = next((f for f in PRETTIER if (root / f).is_file()), None)
    biome = next((f for f in BIOME if (root / f).is_file()), None)
    if not (prettier and biome):
        return []
    return [_diff(biome, "prettier", "format", "clash", "clash", "Prettier and Biome", "one formatter", None,
                  f"you run two formatters: Prettier ({prettier}) and Biome ({biome}). They can rewrite each "
                  "other's output.",
                  "cook keeps both and never adds a third. Pick one and remove the other's config yourself.")]


def differences(project_root: Path, stack_dir: Path, manifest: dict) -> list[dict]:
    """Where the project's config is looser than cook's or clashes with it, ranked most important
    first (security, correctness, clash, style). Pure: reads files, writes nothing.

    Each item: diffKey, piece, severity, setting, yours, cook, file, line, text, trade, useCook
    (cook can switch it precisely with use_cook) and kind (what use_cook would edit)."""
    root = Path(project_root).resolve()
    stack_dir = Path(stack_dir)
    stack = manifest.get("name") or stack_dir.name
    diffs: list[dict] = []
    python = manifest.get("language") == "python" or stack == "python"
    if python:
        _plan_python(root, stack, stack_dir, manifest, diffs)
    elif manifest.get("language") == "go" or stack == "go":
        _plan_go(root, stack, stack_dir, manifest, diffs)
    elif manifest.get("language") == "rust" or stack == "rust":
        _plan_rust(root, stack, stack_dir, manifest, diffs)
    elif manifest.get("language") == "kotlin" or stack == "kotlin":
        pass   # cook adds no Gradle settings of its own, so nothing can be looser than them
    else:
        _plan_web(root, stack, stack_dir, manifest, diffs)
        diffs += _format_clash(root)
    rules = stack_dir / ((manifest.get("floor") or {}).get("rules") or "floor/rules/")
    stems = {p.stem for p in rules.glob("*.yml")} if rules.is_dir() else set()
    out, seen = [], set()
    for d in diffs:
        if d["diffKey"] in seen:
            continue
        seen.add(d["diffKey"])
        floor = FLOOR_COVERS.get(d["setting"])
        if floor in stems:
            d["trade"] += f" cook's security floor rule floor.{floor} also checks this pattern while that rule is on."
        if d["kind"] in USE_COOK_KINDS:
            try:
                use_cook(root, d)
                d["useCook"] = True
            except (LayerError, JsonCError):
                d["useCook"] = False
        if not d["useCook"] and d["kind"] != "clash":     # a clash's trade already says what to remove
            where = f"{d['file']} line {d['line']}" if d["line"] else d["file"]
            d["text"] += f" cook cannot change this for you: edit {where} by hand."
        out.append(d)
    out.sort(key=lambda d: SEVERITY_ORDER.index(d["severity"]))
    return out


# use_cook: switch one difference to cook's value with a minimal, reversible edit


def _undo_for(before: str, after: str, start: int, end_before: int, end_after: int) -> list[dict]:
    """One undo record for a change of before[start:end_before] into after[start:end_after], with
    enough surrounding lines that its `find` text occurs exactly once in `after`."""
    lo, hb, ha = start, end_before, end_after
    while True:
        find = after[lo:ha]
        if find and after.count(find) == 1:
            return [{"find": find, "replace": before[lo:hb]}]
        if lo == 0 and ha == len(after):
            raise LayerError("cannot make a unique undo record")
        lo = after.rfind("\n", 0, max(lo - 1, 0)) + 1 if lo > 0 else 0
        nxt = after.find("\n", ha + 1) if ha < len(after) else -1
        grow = (len(after) if nxt < 0 else nxt) - ha
        ha, hb = ha + grow, hb + grow


def _check_undo(before: str, after: str, undo: list[dict]) -> None:
    """Same steps as revert(): every find once in `after`, then replace in order, gives `before`."""
    text = after
    if any(text.count(u["find"]) != 1 for u in undo):
        raise LayerError("undo record is not unique")
    for u in undo:
        text = text.replace(u["find"], u["replace"], 1)
    if text != before:
        raise LayerError("undo does not restore the file")


def _use_cook_ts(text: str, key: str) -> tuple[str, list[dict]]:
    span = _ts_option_span(text, key)
    if span is None:
        raise LayerError(f"compilerOptions.{key} not found")
    _k0, v0, v1 = span
    if parse_jsonc(text[v0:v1]) is not False:
        raise LayerError(f"compilerOptions.{key} is not false")
    after = text[:v0] + "true" + text[v1:]
    want = parse_jsonc(text)
    want["compilerOptions"][key] = True
    if parse_jsonc(after) != want:
        raise LayerError("the edit did not give the expected tsconfig")
    return after, _undo_for(text, after, v0, v1, v0 + 4)


def _toml_remove_span(t: str, s: int, e: int) -> tuple[int, int]:
    """The text to cut so one array entry t[s:e] goes, with its comma and (if alone) its line."""
    ls = t.rfind("\n", 0, s) + 1
    le = t.find("\n", e)
    le = len(t) if le < 0 else le
    if not t[ls:s].strip() and re.fullmatch(r"[ \t]*,?[ \t]*(#[^\n]*)?\r?", t[e:le]):
        return ls, min(le + 1, len(t))
    m = re.compile(r"[ \t]*,[ \t]*").match(t, e)
    if m:
        return s, m.end()
    k = s
    while k > 0 and t[k - 1] in " \t":
        k -= 1
    if k > 0 and t[k - 1] == ",":
        return k - 1, e
    return s, e


def _use_cook_ruff(text: str, code: str, is_pp: bool) -> tuple[str, list[dict]]:
    keys = _ruff_keys(is_pp, "ignore", "extend-ignore")
    want = tomllib.loads(text)
    node = want.get("tool", {}).get("ruff", {}) if is_pp else want
    for tbl in (node, node.get("lint") if isinstance(node.get("lint"), dict) else {}):
        for k in ("ignore", "extend-ignore"):
            if isinstance(tbl.get(k), list):
                tbl[k] = [c for c in tbl[k] if c != code]
    cur, undo = text, []
    while True:
        hit = next(((s, e) for key, _k0, _c, toks in _toml_arrays(cur) if key in keys
                    for v, s, e in toks if v == code), None)
        if hit is None:
            break
        a, b = _toml_remove_span(cur, *hit)
        nxt = cur[:a] + cur[b:]
        undo = _undo_for(cur, nxt, a, b, a) + undo
        cur = nxt
    if cur == text:
        raise LayerError(f"{code} not found in an ignore list cook can edit")
    try:
        got = tomllib.loads(cur)
    except tomllib.TOMLDecodeError as exc:
        raise LayerError(f"the edit broke the TOML ({exc})") from exc
    if got != want:
        raise LayerError("the edit did not give the expected Ruff settings")
    return cur, undo


def _js_close(t: str, open_at: int) -> tuple[int, int]:
    """t[open_at - 1] opens a list or call. Returns (index of its closing bracket, index of the
    last code character before it, the opener itself when empty). Skips strings and comments."""
    depth, i, n, last = 1, open_at, len(t), open_at - 1
    while i < n:
        c = t[i]
        if t.startswith("//", i):
            j = t.find("\n", i)
            i = n if j < 0 else j
            continue
        if t.startswith("/*", i):
            j = t.find("*/", i + 2)
            if j < 0:
                break
            i = j + 2
            continue
        if c in "\"'`":
            j = i + 1
            while j < n and t[j] != c:
                j += 2 if t[j] == "\\" else 1
            last, i = j, j + 1
            continue
        if c in "([{":
            depth += 1
        elif c in ")]}":
            depth -= 1
            if depth == 0:
                return i, last
        if not c.isspace():
            last = i
        i += 1
    raise LayerError("the exported config list is not closed")


def _use_cook_eslint(text: str, rule: str) -> tuple[str, list[dict]]:
    exports = list(re.finditer(r"^export\s+default\s+", text, re.M))
    if len(exports) != 1:
        raise LayerError("no single `export default` found")
    pos = exports[0].end()
    open_at = _array_or_call_open(text, pos)
    if open_at is None:
        m = re.compile(r"([A-Za-z_$][\w$]*)\s*;?[ \t]*$", re.M).match(text, pos)
        if m:
            d = re.search(rf"^\s*(?:const|let|var)\s+{re.escape(m.group(1))}\s*=\s*", text, re.M)
            if d:
                open_at = _array_or_call_open(text, d.end())
    if open_at is None:
        raise LayerError("the exported config is not an array, defineConfig(...) or tseslint.config(...)")
    close, last = _js_close(text, open_at)
    q = "'" if text.count("'") >= text.count('"') else '"'
    entry = f"{{ rules: {{ {q}{rule}{q}: {q}error{q} }} }}"
    c = text[last]
    if "\n" in text[last + 1:close]:
        ls = text.rfind("\n", 0, last) + 1
        line = text[ls:last + 1]
        indent = line[:len(line) - len(line.lstrip(" \t"))]
        if last == open_at - 1:
            indent += "  "
        ins = ("" if c in ",[(" else ",") + newline_of(text) + indent + entry + ","
    else:
        ins = entry if c in "[(" else (" " + entry if c == "," else ", " + entry)
    at = last + 1
    after = text[:at] + ins + text[at:]
    if _js_close(after, open_at)[0] != close + len(ins):
        raise LayerError("the edit did not land inside the exported config")
    return after, _undo_for(text, after, at, at, at + len(ins))


def use_cook(project_root: Path, diff: dict, text: str | None = None) -> tuple[str, list[dict]]:
    """Switch one difference (from differences()) to cook's value. Returns the new file text and
    undo records in the format revert() reads. `text` is the file's current text (read from disk
    when None). Pure: writes nothing. Raises LayerError when cook cannot change it precisely."""
    kind = diff.get("kind")
    if kind not in USE_COOK_KINDS:
        raise LayerError(f"cook cannot change this kind of difference ({kind}); edit {diff.get('file')} by hand")
    rel = diff["file"]
    if text is None:
        text = read_text(Path(project_root).resolve() / rel)
        if text is None:
            raise LayerError(f"cannot read {rel}")
    setting = diff["setting"]
    try:
        if kind == "tsconfig-option":
            after, undo = _use_cook_ts(text, setting)
        elif kind == "ruff-ignore":
            after, undo = _use_cook_ruff(text, setting, Path(rel).name == "pyproject.toml")
        else:
            if rel.endswith((".cjs", ".cts")):
                raise LayerError(f"{rel} is CommonJS; cook does not edit it")
            after, undo = _use_cook_eslint(text, setting)
    except (JsonCError, tomllib.TOMLDecodeError) as exc:
        raise LayerError(f"cook could not read {rel} ({exc})") from exc
    _check_undo(text, after, undo)
    return after, undo


def apply_override(project_root: Path, diff: dict) -> dict:
    """Write use_cook's edit. Returns a change record (lock `overrides` entry) that revert() undoes:
    it takes out exactly cook's edit, even when the file was edited again later."""
    root = Path(project_root).resolve()
    p = root / diff["file"]
    before = read_text(p)
    if before is None:
        raise LayerError(f"cannot read {diff['file']}")
    after, undo = use_cook(root, diff, before)
    new = after.encode("utf-8")
    p.write_bytes(new)
    return {"diffKey": diff["diffKey"], "path": diff["file"], "action": "layered",
            "sha256After": sha256_bytes(new), "backup": None,
            "inserted": f"{diff['setting']}: {diff.get('yours')} -> {diff.get('cook')}", "undo": undo}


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
    # An override record (apply_override) written without its action still reverts by its undo.
    action = change.get("action") or ("layered" if change.get("diffKey") else None)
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
    name = args.stack or ("python" if (root / "pyproject.toml").is_file() else
                          "go" if (root / "go.mod").is_file() else
                          "rust" if (root / "Cargo.toml").is_file() else
                          "kotlin" if any(root.glob("*.gradle*")) else "web")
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
