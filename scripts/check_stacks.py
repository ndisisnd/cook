#!/usr/bin/env python3
"""Validate cook stack manifests against stacks/stack.schema.json (v1.7.0).

Stdlib only. It runs a small JSON Schema interpreter that covers just the
keywords stack.schema.json uses, then checks things a schema cannot see:
every files[].from, layer[].base and floor path exists on disk, the stack
name matches its folder, the floor commands point at the floor config, and
project manifests (parts[], reserved for v1.8.0) name real cook stacks.

Usage
-----
  check_stacks.py            validate every stacks/*/stack.json
  check_stacks.py PATH ...   validate these manifests (a stack.json, or a
                             project manifest with parts[])

Exit 0 when everything is valid, 1 when any problem is found.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

STACKS = Path(__file__).resolve().parent.parent / "stacks"
SCHEMA = STACKS / "stack.schema.json"

_TYPES = {
    "object": dict, "array": list, "string": str, "boolean": bool,
    "number": (int, float), "integer": int,
}


def _is_type(value, name: str) -> bool:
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


def disk_checks(doc: dict, manifest: Path) -> list[str]:
    """Checks the schema cannot express: paths on disk and cross-field links."""
    errs: list[str] = []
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
    for i, entry in enumerate(doc.get("layer", [])):
        if isinstance(entry, dict) and isinstance(entry.get("base"), str):
            need(stack_dir / "layer" / entry["base"], f"layer[{i}].base")
    floor = doc.get("floor")
    if isinstance(floor, dict):
        if isinstance(floor.get("config"), str):
            need(stack_dir / floor["config"], "floor.config")
        if isinstance(floor.get("rules"), str):
            need(stack_dir / floor["rules"], "floor.rules", is_dir=True)
        cmds = doc.get("commands") or {}
        want = f".cook/{name}/{floor.get('config')}"
        for key in ("floor", "floorFile"):
            cmd = cmds.get(key)
            if isinstance(cmd, str) and want not in cmd:
                errs.append(f"commands.{key}: must point at {want}")
    return errs


def check(manifest: Path, schema: dict) -> list[str]:
    try:
        doc = json.loads(manifest.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return ["file not found"]
    except json.JSONDecodeError as exc:
        return [f"not valid JSON: {exc}"]
    errs = validate(doc, schema, schema)
    if isinstance(doc, dict):
        errs += disk_checks(doc, manifest)
    return errs


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Validate cook stack manifests.")
    ap.add_argument("paths", nargs="*", type=Path,
                    help="manifests to check (default: stacks/*/stack.json)")
    args = ap.parse_args(argv)
    schema = json.loads(SCHEMA.read_text(encoding="utf-8"))
    paths = args.paths or sorted(STACKS.glob("*/stack.json"))
    if not paths:
        print(f"check_stacks: no stack.json found under {STACKS}", file=sys.stderr)
        return 1
    bad = 0
    for p in paths:
        errs = check(p, schema)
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
