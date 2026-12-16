#!/usr/bin/env python3
"""Dart kit proof: bad/ must trip each diagnostic below, good/ must be clean.

    python3 kits/dart/check.py      (needs the Dart SDK; runs `dart pub get` first)

UNPROVEN: written on a machine without the Dart SDK, so it has never run.
Until it passes once, no Dart or Flutter prose moves to the tool.
"""
import shutil
import subprocess
import sys
from pathlib import Path

KIT = Path(__file__).resolve().parent
EXPECT = {
    "avoid_init_to_null", "unnecessary_this", "empty_constructor_bodies",
    "prefer_initializing_formals", "hash_and_equals", "unnecessary_new",
    "unawaited_futures", "avoid_void_async", "always_declare_return_types",
    "type_annotate_public_apis", "avoid_catches_without_on_clauses",
    "use_rethrow_when_possible", "inference_failure_on_collection_literal",
}


def analyze(folder: str) -> set[str]:
    out = subprocess.run(["dart", "analyze", "--format=machine", folder], cwd=KIT,
                         capture_output=True, text=True)
    codes = set()
    for line in (out.stdout + out.stderr).splitlines():
        parts = line.split("|")
        if len(parts) > 3:
            codes.add(parts[2].lower())
    return codes


def main() -> int:
    if not shutil.which("dart"):
        print("SKIP dart kit: Dart SDK not installed (kit is unproven)")
        return 2
    subprocess.run(["dart", "pub", "get"], cwd=KIT, check=True, capture_output=True)
    fails = []
    bad, good = analyze("bad"), analyze("good")
    if EXPECT - bad:
        fails.append(f"bad/ did not trip: {sorted(EXPECT - bad)}")
    if good:
        fails.append(f"good/ tripped: {sorted(good)}")
    for f in fails:
        print("FAIL", f)
    if not fails:
        print(f"OK dart kit: bad/ trips {len(EXPECT)} diagnostics; good/ is clean")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
