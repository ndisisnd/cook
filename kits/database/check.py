#!/usr/bin/env python3
"""Database kit proof: bad/ must trip each squawk rule below, good/ must be clean.

    python3 kits/database/check.py      (needs npx; fetches squawk-cli once into the npm cache)
"""
import json
import subprocess
import sys
from pathlib import Path

KIT = Path(__file__).resolve().parent
SQUAWK = "squawk-cli@2.75.0"
EXPECT = {
    "require-lock-timeout", "require-statement-timeout", "require-concurrent-index-creation",
    "constraint-missing-not-valid", "adding-foreign-key-constraint",
    "adding-field-with-default", "changing-column-type",
}


def squawk(folder: str) -> set[str]:
    files = sorted(str(p) for p in (KIT / folder).glob("*.sql"))
    out = subprocess.run(
        ["npx", "-y", SQUAWK, "-c", str(KIT / ".squawk.toml"), "--reporter", "json", *files],
        capture_output=True, text=True).stdout
    return {v["rule_name"] for v in json.loads(out or "[]")}


def main() -> int:
    fails = []
    bad, good = squawk("bad"), squawk("good")
    if EXPECT - bad:
        fails.append(f"bad/ did not trip: {sorted(EXPECT - bad)}")
    if good:
        fails.append(f"good/ tripped: {sorted(good)}")
    for f in fails:
        print("FAIL", f)
    if not fails:
        print(f"OK database kit: bad/ trips {len(EXPECT)} squawk rules; good/ is clean")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
