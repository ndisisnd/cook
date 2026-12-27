#!/usr/bin/env python3
"""Validate cook stack manifests against stacks/stack.schema.json (v1.9.0).

Stdlib only. It runs a small JSON Schema interpreter that covers just the
keywords stack.schema.json uses, then checks things a schema cannot see:
every files[].from, layer[].base and floor path exists on disk, the stack
name matches its folder, the floor commands point at the floor config,
project manifests (parts[]) name real cook stacks, and custom stacks
(source: custom, v1.8.0) keep at least one check, have a proof for every
command and sit in the folder their part root names.

v1.9.0 pieces: a shipped stack must have a `pieces` map; every file, layer
entry, package, install tool and command belongs to exactly one piece,
`needs` names real pieces and has no cycles, and the floor piece points at
the floor rules.

Usage
-----
  check_stacks.py                 validate every stacks/*/stack.json
  check_stacks.py PATH ...        validate these manifests (a stack.json, a
                                  custom stack, or a project manifest with parts[])
  check_stacks.py --custom PATH   validate one custom stack manifest
                                  (.cook/stacks/<slug>/stack.json); fails when
                                  PATH is not a custom stack. Repeatable.

Exit 0 when everything is valid, 1 when any problem is found.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
import tomllib
from pathlib import Path

STACKS = Path(__file__).resolve().parent.parent / "stacks"
SCHEMA = STACKS / "stack.schema.json"

_TYPES = {
    "object": dict, "array": list, "string": str, "boolean": bool,
    "number": (int, float), "integer": int,
}


def _is_type(value, name) -> bool:
    if isinstance(name, list):  # JSON Schema type union, e.g. ["string", "null"]
        return any(_is_type(value, n) for n in name)
    if name == "null":
        return value is None
    if isinstance(value, bool) and name in ("integer", "number"):
        return False
    return isinstance(value, _TYPES[name])


def _resolve(root: dict, ref: str) -> dict:
    if not ref.startswith("#/"):
        raise ValueError(f"unsupported $ref {ref}")
    node = root
    for part in ref[2:].split("/"):
        node = node[part]
    return node


def _where(path: str) -> str:
    return path or "(top level)"


def validate(value, schema: dict, root: dict, path: str = "") -> list[str]:
    """Return error strings for value against schema (keyword subset)."""
    errs: list[str] = []
    if "$ref" in schema:
        errs += validate(value, _resolve(root, schema["$ref"]), root, path)
    t = schema.get("type")
    if t and not _is_type(value, t):
        return errs + [f"{_where(path)}: expected {t}, got {type(value).__name__}"]
    if "const" in schema and value != schema["const"]:
        errs.append(f"{_where(path)}: must be {schema['const']!r}")
    if "enum" in schema and value not in schema["enum"]:
        errs.append(f"{_where(path)}: {value!r} is not one of {schema['enum']}")
    if isinstance(value, str):
        if len(value) < schema.get("minLength", 0):
            errs.append(f"{_where(path)}: must not be empty")
        pat = schema.get("pattern")
        if pat and not re.search(pat, value):
            errs.append(f"{_where(path)}: {value!r} does not match {pat}")
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        if "minimum" in schema and value < schema["minimum"]:
            errs.append(f"{_where(path)}: must be >= {schema['minimum']}")
    if isinstance(value, list):
        if len(value) < schema.get("minItems", 0):
            errs.append(f"{_where(path)}: needs at least {schema['minItems']} item(s)")
        if schema.get("uniqueItems"):
            seen = [json.dumps(v, sort_keys=True) for v in value]
            dups = sorted({s for s in seen if seen.count(s) > 1})
            if dups:
                errs.append(f"{_where(path)}: duplicate items {', '.join(dups)}")
        if "items" in schema:
            for i, item in enumerate(value):
                errs += validate(item, schema["items"], root, f"{path}[{i}]")
    if isinstance(value, dict):
        for key in schema.get("required", []):
            if key not in value:
                errs.append(f"{_where(path)}: missing required field {key!r}")
        props = schema.get("properties", {})
        extra = schema.get("additionalProperties", True)
        for key, sub in value.items():
            sub_path = f"{path}.{key}" if path else key
            if key in props:
                errs += validate(sub, props[key], root, sub_path)
            elif extra is False:
                errs.append(f"{_where(path)}: unknown field {key!r}")
            elif isinstance(extra, dict):
                errs += validate(sub, extra, root, sub_path)
    for sub in schema.get("allOf", []):
        errs += validate(value, sub, root, path)
    if "if" in schema:
        branch = "then" if not validate(value, schema["if"], root, path) else "else"
        if branch in schema:
            errs += validate(value, schema[branch], root, path)
    return errs


def _show(path: Path) -> str:
    try:
        return str(path.resolve().relative_to(STACKS.parent))
    except ValueError:
        return str(path)


CHECK_SLOTS = ("typecheck", "lint", "lintFile")


def custom_slug(part_root: str) -> str:
    r = part_root.strip("/")
    return "root" if r in ("", ".") else r.replace("/", "-")


def custom_checks(doc: dict, manifest: Path) -> list[str]:
    """Custom stack rules the schema cannot express (SPEC "Custom stacks")."""
    errs: list[str] = []
    cmds = doc.get("commands") if isinstance(doc.get("commands"), dict) else {}
    proof = doc.get("proof") if isinstance(doc.get("proof"), dict) else {}
    if not any(k in cmds for k in CHECK_SLOTS):
        errs.append("commands: needs at least one of typecheck, lint, lintFile")
    for k in sorted(set(cmds) - set(proof)):
        errs.append(f"proof.{k}: missing (every command must have been checked)")
    for k in sorted(set(proof) - set(cmds)):
        errs.append(f"proof.{k}: no command {k!r}")
    other = doc.get("other") if isinstance(doc.get("other"), dict) else {}
    for k in sorted(set(other) - set(cmds)):
        errs.append(f"other.{k}: no command {k!r} (a typed command must also be in commands)")
    try:
        inside = manifest.resolve().is_relative_to(STACKS.resolve())
    except OSError:
        inside = False
    if inside:
        errs.append("custom stacks never ship in cook's stacks/ folder; they live in one repo's .cook/stacks/")
    root = doc.get("partRoot")
    parent = manifest.parent
    if (isinstance(root, str) and parent.parent.name == "stacks" and parent.parent.parent.name == ".cook"
            and not re.fullmatch(re.escape(custom_slug(root)) + r"(-[0-9]+)?", parent.name)):
        # A "-N" suffix is how setup keeps colliding slugs apart (apps/web vs apps-web).
        errs.append(f"partRoot: {root!r} belongs in .cook/stacks/{custom_slug(root)}/, not {parent.name}/")
    return errs


def _norm_py(name: str) -> str:
    m = re.match(r"[A-Za-z0-9._-]+", name.strip())
    return re.sub(r"[-_.]+", "-", m.group(0)).lower() if m else name


def _py_dev_names(doc: dict, stack_dir: Path) -> list[str] | None:
    """Package names in the dev group of the stack's pyproject.toml (the file copied to pyproject.toml)."""
    for f in doc.get("files", []):
        if isinstance(f, dict) and f.get("to") == "pyproject.toml" and isinstance(f.get("from"), str):
            try:
                data = tomllib.loads((stack_dir / f["from"]).read_text(encoding="utf-8"))
            except (OSError, tomllib.TOMLDecodeError):
                return None
            dev = (data.get("dependency-groups") or {}).get("dev") or []
            return [_norm_py(s) for s in dev if isinstance(s, str)]
    return []


def _cycle(needs: dict[str, list[str]]) -> list[str] | None:
    state: dict[str, int] = {}
    stack: list[str] = []

    def visit(n: str) -> list[str] | None:
        state[n] = 1
        stack.append(n)
        for m in needs.get(n, []):
            if state.get(m) == 1:
                return stack[stack.index(m):] + [m]
            if m in needs and not state.get(m):
                found = visit(m)
                if found:
                    return found
        stack.pop()
        state[n] = 2
        return None

    for n in needs:
        if not state.get(n):
            found = visit(n)
            if found:
                return found
    return None


def pieces_checks(doc: dict, stack_dir: Path, shipped: bool) -> list[str]:
    """v1.9.0: everything in the manifest belongs to exactly one piece (SPEC "Pieces")."""
    pieces = doc.get("pieces")
    if pieces is None:
        return ["pieces: required for stacks shipped in cook's stacks/ folder (v1.9.0)"] if shipped else []
    if not isinstance(pieces, dict):
        return []
    errs: list[str] = []
    python = doc.get("language") == "python"
    files = [f.get("to") for f in doc.get("files", []) if isinstance(f, dict)]
    layer = [e.get("file") for e in doc.get("layer", []) if isinstance(e, dict)]
    if python:
        pkgs = _py_dev_names(doc, stack_dir)
        if pkgs is None:
            errs.append("pieces: cannot read the dev group of the stack's pyproject.toml")
            pkgs = []
    else:
        pkgs = list((doc.get("devDependencies") or {}).keys())
    tools = [str(t) for t in doc.get("installTools") or []]
    cmds = list((doc.get("commands") or {}).keys())
    norm = _norm_py if python else (lambda s: s)
    for field, wanted, what in (("files", files, "files[].to"), ("layer", layer, "layer[].file"),
                                ("packages", pkgs, "dev dependency"), ("installTools", tools, "installTools entry"),
                                ("commands", cmds, "command")):
        owners: dict[str, list[str]] = {}
        for pid, piece in pieces.items():
            if not isinstance(piece, dict):
                continue
            for item in piece.get(field) or []:
                key = norm(item) if field == "packages" else item
                owners.setdefault(key, []).append(pid)
        for item in wanted:
            got = owners.get(item, [])
            if not got:
                errs.append(f"pieces: {what} {item!r} belongs to no piece")
            elif len(got) > 1:
                errs.append(f"pieces: {what} {item!r} belongs to {len(got)} pieces ({', '.join(got)})")
        for item in sorted(set(owners) - set(wanted)):
            errs.append(f"pieces.{owners[item][0]}.{field}: {item!r} is not a {what} of this stack")
    needs = {pid: [n for n in (p.get("needs") or [])] for pid, p in pieces.items() if isinstance(p, dict)}
    for pid, ns in needs.items():
        for n in ns:
            if n == pid:
                errs.append(f"pieces.{pid}.needs: a piece cannot need itself")
            elif n not in pieces:
                errs.append(f"pieces.{pid}.needs: {n!r} is not a piece of this stack")
    cyc = _cycle({k: [n for n in v if n != k] for k, v in needs.items()})
    if cyc:
        errs.append(f"pieces: needs go round in a circle ({' -> '.join(cyc)})")
    floor = doc.get("floor")
    fp = pieces.get("floor") if isinstance(pieces.get("floor"), dict) else None
    if isinstance(floor, dict):
        if fp is None:
            errs.append("pieces.floor: required when the stack has a floor")
        elif fp.get("rules") != floor.get("rules"):
            errs.append(f"pieces.floor.rules: must be {floor.get('rules')!r} (floor.rules)")
    elif fp is not None and "rules" in fp:
        errs.append("pieces.floor.rules: the stack has no floor")
    for pid, p in pieces.items():
        if pid != "floor" and isinstance(p, dict) and "rules" in p:
            errs.append(f"pieces.{pid}.rules: only the floor piece has rules")
    return errs


def disk_checks(doc: dict, manifest: Path) -> list[str]:
    """Checks the schema cannot express: paths on disk and cross-field links."""
    errs: list[str] = []
    if doc.get("source") == "custom" and "parts" not in doc:
        return custom_checks(doc, manifest)
    if "parts" in doc:
        roots = [p.get("root") for p in doc.get("parts", []) if isinstance(p, dict)]
        norm = [str(Path(r)) for r in roots if isinstance(r, str)]
        for r in sorted({r for r in norm if norm.count(r) > 1}):
            errs.append(f"parts: root {r!r} is listed more than once")
        for i, part in enumerate(doc.get("parts", [])):
            if not isinstance(part, dict) or part.get("source", "cook") != "cook":
                continue
            stack = part.get("stack")
            if isinstance(stack, str) and not (STACKS / stack / "stack.json").is_file():
                errs.append(f"parts[{i}].stack: no cook stack named {stack!r} in {STACKS}")
        return errs

    stack_dir = manifest.parent
    name = doc.get("name")
    if manifest.parent.parent.resolve() == STACKS.resolve() and name != stack_dir.name:
        errs.append(f"name: {name!r} must match its folder {stack_dir.name!r}")

    def need(path: Path, label: str, is_dir: bool = False) -> None:
        ok = path.is_dir() if is_dir else path.is_file()
        if not ok:
            kind = "folder" if is_dir else "file"
            errs.append(f"{label}: missing {kind} {_show(path)}")

    tos = []
    for i, f in enumerate(doc.get("files", [])):
        if isinstance(f, dict) and isinstance(f.get("from"), str):
            need(stack_dir / f["from"], f"files[{i}].from")
            tos.append(f.get("to"))
    for t in sorted({t for t in tos if tos.count(t) > 1 and t}):
        errs.append(f"files: destination {t!r} is used more than once")
    js = doc.get("javascript")
    if isinstance(js, dict):   # web 0.6.0: the files for a project with only JavaScript
        js_files = [f for f in js.get("files") or [] if isinstance(f, dict)]
        for i, f in enumerate(js_files):
            if isinstance(f.get("from"), str):
                need(stack_dir / f["from"], f"javascript.files[{i}].from")
        js_tos = [f.get("to") for f in js_files]
        for t in sorted({t for t in js_tos if js_tos.count(t) > 1 and t}):
            errs.append(f"javascript.files: destination {t!r} is used more than once")
        for name_ in js.get("without") or []:
            if name_ not in (doc.get("devDependencies") or {}):
                errs.append(f"javascript.without: {name_!r} is not a dev dependency of this stack")
    for i, entry in enumerate(doc.get("layer", [])):
        if isinstance(entry, dict) and isinstance(entry.get("base"), str):
            need(stack_dir / "layer" / entry["base"], f"layer[{i}].base")
    floor = doc.get("floor")
    if isinstance(floor, dict):
        if isinstance(floor.get("config"), str):
            need(stack_dir / floor["config"], "floor.config")
        if isinstance(floor.get("rules"), str):
            need(stack_dir / floor["rules"], "floor.rules", is_dir=True)
        if isinstance(floor.get("candidates"), str):   # v1.11.0: rules built from the code
            cdir = stack_dir / floor["candidates"]
            need(cdir / "rules", "floor.candidates rules/", is_dir=True)
            base = {p.name for p in (stack_dir / floor.get("rules", "")).glob("*.yml")} \
                if isinstance(floor.get("rules"), str) else set()
            for r in sorted((cdir / "rules").glob("*.yml")):
                if not (cdir / "when" / r.name).is_file():
                    errs.append(f"floor.candidates: {r.name} has no trigger when/{r.name}")
                if r.name in base:
                    errs.append(f"floor.candidates: {r.name} is also a base floor rule")
        cmds = doc.get("commands") or {}
        want = f".cook/{name}/{floor.get('config')}"
        for key in ("floor", "floorFile"):
            cmd = cmds.get(key)
            if isinstance(cmd, str) and want not in cmd:
                errs.append(f"commands.{key}: must point at {want}")
    errs += pieces_checks(doc, stack_dir, manifest.parent.parent.resolve() == STACKS.resolve())
    return errs


def check(manifest: Path, schema: dict, custom: bool = False) -> list[str]:
    try:
        doc = json.loads(manifest.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return ["file not found"]
    except json.JSONDecodeError as exc:
        return [f"not valid JSON: {exc}"]
    if custom and (not isinstance(doc, dict) or doc.get("source") != "custom" or "parts" in doc):
        return ['not a custom stack manifest (needs "source": "custom")']
    errs = validate(doc, schema, schema)
    if isinstance(doc, dict):
        errs += disk_checks(doc, manifest)
    return errs


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Validate cook stack manifests.")
    ap.add_argument("paths", nargs="*", type=Path,
                    help="manifests to check (default: stacks/*/stack.json)")
    ap.add_argument("--custom", action="append", type=Path, default=[], metavar="PATH",
                    help="a custom stack manifest (.cook/stacks/<slug>/stack.json) to check")
    args = ap.parse_args(argv)
    schema = json.loads(SCHEMA.read_text(encoding="utf-8"))
    jobs = [(p, False) for p in args.paths] + [(p, True) for p in args.custom]
    if not jobs:
        jobs = [(p, False) for p in sorted(STACKS.glob("*/stack.json"))]
    paths = [p for p, _ in jobs]
    if not paths:
        print(f"check_stacks: no stack.json found under {STACKS}", file=sys.stderr)
        return 1
    bad = 0
    for p, custom in jobs:
        errs = check(p, schema, custom)
        if errs:
            bad += 1
            print(f"FAIL {p}")
            for e in errs:
                print(f"  - {e}")
        else:
            print(f"ok   {p}")
    print(f"check_stacks: {len(paths) - bad}/{len(paths)} valid")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
