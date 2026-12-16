#!/usr/bin/env python3
"""Swift kit proof: bad/ must trip each rule below, good/ must be clean.

    python3 kits/swift/check.py      (needs swiftlint and swiftc on PATH)
"""
import json
import subprocess
import sys
from pathlib import Path

KIT = Path(__file__).resolve().parent
EXPECT_LINT = {
    "force_unwrapping", "force_try", "implicitly_unwrapped_optional", "empty_count",
    "first_where", "unchecked_sendable", "no_print", "no_raw_unfair_lock",
    "disable_needs_reason",
}
EXPECT_COMPILER = "SendingClosureRisksDataRace"


def lint(folder: str) -> set[str]:
    out = subprocess.run(
        ["swiftlint", "lint", "--quiet", "--reporter", "json", "--config",
         str(KIT / ".swiftlint.yml"), str(KIT / folder)],
        capture_output=True, text=True).stdout
    return {v["rule_id"] for v in json.loads(out or "[]")}


def compile_race(folder: str) -> str:
    r = subprocess.run(
        ["swiftc", "-swift-version", "6", "-parse-as-library", "-emit-sil",
         "-o", "/dev/null", str(KIT / folder / "Race.swift")],
        capture_output=True, text=True)
    return r.stdout + r.stderr


def main() -> int:
    fails = []
    bad, good = lint("bad"), lint("good")
    if EXPECT_LINT - bad:
        fails.append(f"bad/ did not trip: {sorted(EXPECT_LINT - bad)}")
    if good:
        fails.append(f"good/ tripped: {sorted(good)}")
    if EXPECT_COMPILER not in compile_race("bad"):
        fails.append(f"bad/Race.swift did not raise {EXPECT_COMPILER} in Swift 6 mode")
    if "error" in compile_race("good"):
        fails.append("good/Race.swift does not compile in Swift 6 mode")
    for f in fails:
        print("FAIL", f)
    if not fails:
        print(f"OK swift kit: bad/ trips {len(EXPECT_LINT)} SwiftLint rules and "
              f"{EXPECT_COMPILER}; good/ is clean")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
