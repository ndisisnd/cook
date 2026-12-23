#!/usr/bin/env python3
"""cook shelf guards for v1.6.0 (compression). Dev tool only, stdlib only.

    python3 tests/check_shelves.py [--budgets tests/budgets.json]

Checks, per shelf (`standards/<domain>/`):

  FAIL  routes      an `_INDEX.md` table row names a ref that does not exist
  FAIL  reachable   a ref has no route (no `_INDEX.md` row, not on the
                    `Core refs` line, and — for global — no vocab tag), unless
                    the budgets file lists it under `known_unrouted`
  FAIL  tokens      shelf body tokens exceed the shelf's `max_tokens`
  FAIL  skill_rules `SKILL.md` rule lines exceed `max_skill_rules`
  FAIL  severity    for shelves listed in `converted`: a rule line in SKILL.md or
                    a ref that sits under no Critical/Major heading
  WARN  wording     function-word density of the shelf fell more than 20% below
                    its baseline (a hint of telegraphic compression; warn-only,
                    because shelf averages differ too much to gate on)
  INFO  target      tokens vs the v1.6.0 target (never fails)

Budgets start at today's size (no growth) and are lowered shelf by shelf as
Phase 2 lands. Exit codes: 0 pass, 1 fail, 2 usage.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from cook_route import index_rows, refs_of, core_names  # noqa: E402
from rule_inventory import extract_rules, strip_frontmatter  # noqa: E402

FUNCTION_WORDS = set(
    "a an the and or but of to in on for with by from at as is are be was were "
    "it its this that these those than then so if when while because which who "
    "not no do does can will should".split()
)
SEV_HEAD_RE = re.compile(r"^#{1,6}\s+.*\b(Critical|Major)\b")


def shelves() -> list[str]:
    return sorted(p.name for p in (ROOT / "standards").iterdir()
                  if p.is_dir() and (p / "SKILL.md").exists())


def files_of(d: str) -> list[Path]:
    base = ROOT / "standards" / d
    return [base / "SKILL.md"] + sorted((base / "refs").glob("*.md"))


def body(p: Path) -> str:
    return strip_frontmatter(p.read_text(encoding="utf-8"))


def fw_density(text: str) -> float:
    words = re.findall(r"[A-Za-z']+", text)
    return sum(1 for w in words if w.lower() in FUNCTION_WORDS) / max(len(words), 1)


def vocab_tags() -> set[str]:
    p = ROOT / "vocab" / "tag-vocabulary.json"
    return set(json.loads(p.read_text(encoding="utf-8"))["tags"])


def measure(d: str) -> dict:
    files = files_of(d) + [ROOT / "standards" / d / "_INDEX.md"]
    text = "\n".join(body(f) for f in files if f.exists())
    skill_rules = [r for r in extract_rules(body(files[0]), "SKILL.md") if r["kind"] == "rule"]
    return {
        "tokens": round(len(text.encode("utf-8")) / 4),
        "skill_rules": len(skill_rules),
        "fw_density": round(fw_density(text), 4),
    }


def check(d: str, b: dict, known_unrouted: set[str], converted: set[str],
          tags: set[str]) -> tuple[list[str], list[str], list[str]]:
    fails, warns, info = [], [], []
    have = set(refs_of(d))
    rows = index_rows(d)
    routed = set()
    for row in rows:
        if not row["refs"]:
            fails.append(f"routes: an _INDEX.md row resolves to no ref "
                         f"(keywords: {', '.join(row['keywords'][:3])})")
        routed.update(row["refs"])
    for n in core_names(d):
        routed.add(n.split("/")[-1] if n.startswith(f"{d}/") or "/" not in n else "")
    if d == "global":
        routed.update(have & tags)
    for ref in sorted(have - routed):
        key = f"{d}/{ref}"
        if key in known_unrouted:
            warns.append(f"reachable: {key} has no route (known; fix in Phase 2)")
        else:
            fails.append(f"reachable: {key} has no route — auto mode can never load it")

    m = measure(d)
    if b.get("max_tokens") is not None and m["tokens"] > b["max_tokens"]:
        fails.append(f"tokens: {m['tokens']} > max {b['max_tokens']}")
    if b.get("max_skill_rules") is not None and m["skill_rules"] > b["max_skill_rules"]:
        fails.append(f"skill_rules: {m['skill_rules']} > max {b['max_skill_rules']}")
    if b.get("fw_density") and m["fw_density"] < 0.8 * b["fw_density"]:
        warns.append(f"wording: function-word density {m['fw_density']} is >20% below "
                     f"baseline {b['fw_density']} — check for telegraphic text")
    if b.get("target_tokens"):
        pct = 100 * (m["tokens"] - b["target_tokens"]) / b["target_tokens"]
        info.append(f"target: {m['tokens']} tokens vs target {b['target_tokens']} ({pct:+.0f}%)")

    if d in converted:
        for f in files_of(d):
            lines = body(f).splitlines()
            under = False
            for r in extract_rules(body(f), str(f)):
                if r["kind"] != "rule":
                    continue
                # nearest heading above the rule line
                under = False
                for ln in reversed(lines[:r["line"] - 1]):
                    if ln.startswith("#"):
                        under = bool(SEV_HEAD_RE.match(ln))
                        if ln.startswith("## ") or under:
                            break
                if not under:
                    fails.append(f"severity: {f.relative_to(ROOT)}:{r['line']} "
                                 f"is under no Critical/Major heading")
    return fails, warns, info


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--budgets", type=Path, default=ROOT / "tests/budgets.json")
    ap.add_argument("--init", action="store_true",
                    help="write a budgets file from today's sizes (no growth allowed)")
    ap.add_argument("--quiet", action="store_true", help="hide INFO lines")
    args = ap.parse_args(argv)

    if args.init:
        data = {"_note": "v1.6.0 shelf budgets. max_* fail; target_tokens is info only. "
                         "Lower max_* as each shelf lands in Phase 2.",
                "converted": [], "known_unrouted": [], "shelves": {}}
        if args.budgets.exists():
            old = json.loads(args.budgets.read_text(encoding="utf-8"))
            data["converted"] = old.get("converted", [])
            data["known_unrouted"] = old.get("known_unrouted", [])
        for d in shelves():
            m = measure(d)
            data["shelves"][d] = {"max_tokens": m["tokens"], "max_skill_rules": m["skill_rules"],
                                  "fw_density": m["fw_density"], "target_tokens": None}
        args.budgets.write_text(json.dumps(data, indent=1) + "\n", encoding="utf-8")
        print(f"wrote {args.budgets}")
        return 0

    if not args.budgets.exists():
        print(f"error: {args.budgets} missing (run with --init)", file=sys.stderr)
        return 2
    cfg = json.loads(args.budgets.read_text(encoding="utf-8"))
    known, converted, tags = set(cfg.get("known_unrouted", [])), set(cfg.get("converted", [])), vocab_tags()
    nfail = 0
    for d in shelves():
        fails, warns, info = check(d, cfg["shelves"].get(d, {}), known, converted, tags)
        nfail += len(fails)
        for x in fails:
            print(f"FAIL {d}: {x}")
        for x in warns:
            print(f"WARN {d}: {x}")
        if not args.quiet:
            for x in info:
                print(f"INFO {d}: {x}")
    print("FAIL" if nfail else "OK")
    return 1 if nfail else 0


if __name__ == "__main__":
    sys.exit(main())
