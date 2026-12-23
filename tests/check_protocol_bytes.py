#!/usr/bin/env python3
"""Byte-budget gate for the protocol text the model reads per cook call (v1.2.0 Phase 4).

    python3 tests/check_protocol_bytes.py

Which files each path reads (taken from the docs themselves):
  auto   : SKILL.md body (always) + refs/protocol-cook.md. SKILL.md points to
           protocol-cook.md only for /cook args or a telemetry flag, so a bare
           run reads less; the budget counts the worst case.
  flags  : the same two files. protocol-cook.md tells the model to pass the raw
           text as `cook_run.py --args`, so refs/protocol-explicit.md is NOT read.
           The check fails if SKILL.md or protocol-cook.md route the model to
           protocol-explicit.md or protocol-manual.md.
  telemetry flag: + refs/telemetry.md (reported, not budgeted).
"Body" = SKILL.md after the closing frontmatter fence.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LIMITS = {"SKILL body": 1200, "protocol-cook": 2500, "auto per call": 4000, "flags per call": 4000}
results: list[bool] = []


def size(p: Path) -> int:
    return len(p.read_bytes())


def check(desc: str, ok: bool, detail: str = "") -> None:
    results.append(ok)
    print(f"  [{'PASS' if ok else 'FAIL'}] {desc}" + ("" if ok else f" -- {detail}"))


def main() -> int:
    skill = (ROOT / "SKILL.md").read_text(encoding="utf-8")
    m = re.match(r"---\n.*?\n---\n", skill, re.S)
    body = skill[m.end():] if m else skill
    body_b = len(body.encode("utf-8"))
    cook_p = ROOT / "refs" / "protocol-cook.md"
    cook_b = size(cook_p)
    explicit_b = size(ROOT / "refs" / "protocol-explicit.md")
    manual_b = size(ROOT / "refs" / "protocol-manual.md")
    tele_b = size(ROOT / "refs" / "telemetry.md")
    auto = body_b + cook_b
    flags = body_b + cook_b          # explicit.md is not read (see --args below)

    print(f"SKILL body {body_b}  protocol-cook {cook_b}  protocol-explicit {explicit_b}  "
          f"protocol-manual {manual_b}  telemetry {tele_b}")
    print(f"auto per call {auto}  flags per call {flags}  "
          f"(flags + explicit grammar, if read by hand: {flags + explicit_b})")
    check(f"SKILL body {body_b} <= {LIMITS['SKILL body']}", body_b <= LIMITS["SKILL body"])
    check(f"protocol-cook {cook_b} <= {LIMITS['protocol-cook']}", cook_b <= LIMITS["protocol-cook"])
    check(f"auto per call {auto} <= {LIMITS['auto per call']}", auto <= LIMITS["auto per call"])
    check(f"flags per call {flags} <= {LIMITS['flags per call']}", flags <= LIMITS["flags per call"])
    cook_txt = cook_p.read_text(encoding="utf-8")
    check("protocol-cook tells the model to pass raw args with --args", "--args" in cook_txt)
    for name, txt in (("SKILL.md body", body), ("protocol-cook.md", cook_txt)):
        # a link to the manual is allowed in SKILL.md (Codex pointer) but never an instruction to read the grammar
        check(f"{name} does not route the model to protocol-explicit.md", "protocol-explicit" not in txt)
    check("protocol-cook does not route the model to protocol-manual.md", "protocol-manual" not in cook_txt)
    fm = re.match(r"---\n(.*?)\n---\n", skill, re.S)
    check("frontmatter present with name, description, triggers",
          bool(fm) and all(k in fm.group(1) for k in ("name: cook", "description:", "triggers:")))
    failed = results.count(False)
    print(f"\n{len(results) - failed}/{len(results)} passed")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
