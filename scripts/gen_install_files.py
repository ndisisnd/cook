#!/usr/bin/env python3
"""Regenerate install.sh's FILES=( ... ) array from the working tree.

The array was hand-maintained (114 entries) and drifted from disk. This script
derives it from `git ls-files --cached --others --exclude-standard` — tracked
plus untracked-but-not-ignored files — filtered to the runtime surface:

  SKILL.md, agents/, refs/, vocab/, scripts/, standards/, the runtime
  parts of stacks/ (see stack_files below), and the kit files setup offers

Gitignored content (local shelves, dev dirs) is excluded automatically,
matching the shipping policy. Run after adding/removing any runtime file:

  python3 scripts/gen_install_files.py
"""
from __future__ import annotations

import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
INSTALL = ROOT / "install.sh"
PREFIXES = ("agents/", "refs/", "vocab/", "scripts/", "standards/")
STACK_SHARED = {"stacks/SPEC.md", "stacks/stack.schema.json"}
# v1.9.0: mobile kit files that cook_detect.kit_suggestions() offers during setup.
KIT_FILES = {"kits/dart/analysis_options.yaml", "kits/apple/verify-release.sh"}


def stack_files(listed: list[str]) -> set[str]:
    """What `cook_stack.py` (and check_stacks.py) read at runtime, per stack:
    stack.json, SKILL.md, refs/, every files[].from, layer/, the floor config and
    floor rules dir. Not shipped: fixtures/, test.mjs, .work/, floor/rule-tests/
    (proof material for maintainers), and MIGRATION.md (maintainer history of
    where old shelf rules went; no script or agent reads it at runtime)."""
    keep = {f for f in listed if f in STACK_SHARED}
    for manifest in sorted((ROOT / "stacks").glob("*/stack.json")):
        base = f"stacks/{manifest.parent.name}/"
        data = json.loads(manifest.read_text(encoding="utf-8"))
        exact = {base + "stack.json", base + "SKILL.md", base + "_INDEX.md"}  # v1.12.0: router reads it
        exact |= {base + f["from"] for f in data.get("files", []) if f.get("from")}
        floor = data.get("floor") or {}
        if floor.get("config"):
            exact.add(base + floor["config"])
        dirs = [base + "refs/", base + "layer/"]
        if floor.get("rules"):
            dirs.append(base + floor["rules"].rstrip("/") + "/")
        if floor.get("candidates"):
            dirs.append(base + floor["candidates"].rstrip("/") + "/")
        keep |= {f for f in listed if f in exact or f.startswith(tuple(dirs))}
    return keep


def runtime_files() -> list[str]:
    out = subprocess.run(
        ["git", "ls-files", "--cached", "--others", "--exclude-standard"],
        cwd=ROOT, capture_output=True, text=True, check=True,
    ).stdout.splitlines()
    keep = {f for f in out if f == "SKILL.md" or f.startswith(PREFIXES)}
    keep |= stack_files(out)
    keep |= {f for f in out if f in KIT_FILES}
    return sorted(keep, key=lambda f: (f != "SKILL.md", f))


def main() -> int:
    files = runtime_files()
    text = INSTALL.read_text()
    block = "FILES=(\n" + "".join(f"  {f}\n" for f in files) + ")"
    new_text, n = re.subn(r"FILES=\(\n(?:[^)]*?\n)\)", block, text, count=1)
    if n != 1:
        print("error: FILES=( ... ) block not found in install.sh", file=sys.stderr)
        return 1
    INSTALL.write_text(new_text)
    print(f"install.sh FILES regenerated: {len(files)} entries")
    return 0


if __name__ == "__main__":
    sys.exit(main())
