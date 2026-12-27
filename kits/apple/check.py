#!/usr/bin/env python3
"""Apple kit proof: bad/ must trip each check below, good/ must be clean.

    python3 kits/apple/check.py      (needs swiftlint, swiftc and codesign: macOS only)

Three parts: the SwiftLint rules for outdated SwiftUI patterns, the release
.xcconfig settings, and verify-release.sh on two ad-hoc-signed binaries
(notarization is skipped with --local; it needs a Developer ID account).
"""
import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

KIT = Path(__file__).resolve().parent
EXPECT_LINT = {
    "accessibility_label_for_image", "accessibility_trait_for_button", "private_swiftui_state",
    "preview_provider", "legacy_observation", "navigation_view", "string_format",
    "fixed_font_size", "ui_test_sleep",
}
RELEASE = {
    "ENABLE_HARDENED_RUNTIME": "YES", "ENABLE_APP_SANDBOX": "YES",
    "CODE_SIGN_INJECT_BASE_ENTITLEMENTS": "NO", "ONLY_ACTIVE_ARCH": "NO",
    "SWIFT_TREAT_WARNINGS_AS_ERRORS": "YES",
}
DEBUG_ENTS = """<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0"><dict><key>com.apple.security.get-task-allow</key><true/></dict></plist>
"""


def lint(folder: str) -> set[str]:
    out = subprocess.run(
        ["swiftlint", "lint", "--quiet", "--reporter", "json", "--config",
         str(KIT / ".swiftlint.yml"), str(KIT / folder)],
        capture_output=True, text=True).stdout
    return {v["rule_id"] for v in json.loads(out or "[]")}


def xcconfig_misses(path: Path) -> set[str]:
    got = {}
    for line in path.read_text().splitlines():
        m = re.match(r"\s*([A-Z_]+)\s*=\s*(\S+)", line)
        if m:
            got[m[1]] = m[2]
    return {k for k, v in RELEASE.items() if got.get(k) != v}


def release_script(tmp: Path) -> tuple[int, int, int]:
    """Exit codes for a good binary, a debug-signed one, and a good one whose
    entitlements codesign fails to read (a fake codesign on PATH)."""
    (tmp / "main.swift").write_text('print("kit")\n')
    (tmp / "debug.entitlements").write_text(DEBUG_ENTS)
    subprocess.run(["swiftc", "-o", str(tmp / "good"), str(tmp / "main.swift")], check=True)
    subprocess.run(["cp", str(tmp / "good"), str(tmp / "bad")], check=True)
    sign = ["codesign", "-f", "-s", "-", "--options", "runtime"]
    subprocess.run(sign + [str(tmp / "good")], check=True, capture_output=True)
    subprocess.run(sign + ["--entitlements", str(tmp / "debug.entitlements"), str(tmp / "bad")],
                   check=True, capture_output=True)
    fake = tmp / "bin" / "codesign"
    fake.parent.mkdir()
    fake.write_text('#!/bin/sh\ncase "$*" in *--entitlements*) exit 1;; esac\nexec /usr/bin/codesign "$@"\n')
    fake.chmod(0o755)
    broken = dict(os.environ, PATH=f"{fake.parent}:{os.environ['PATH']}")
    run = lambda b, env=None: subprocess.run([str(KIT / "verify-release.sh"), str(tmp / b), "--local"],
                                             capture_output=True, env=env).returncode
    return run("good"), run("bad"), run("good", broken)


def main() -> int:
    fails = []
    bad, good = lint("bad"), lint("good")
    if EXPECT_LINT - bad:
        fails.append(f"bad/ did not trip: {sorted(EXPECT_LINT - bad)}")
    if good:
        fails.append(f"good/ tripped: {sorted(good)}")
    if xcconfig_misses(KIT / "good/Release.xcconfig"):
        fails.append(f"good/Release.xcconfig misses {sorted(xcconfig_misses(KIT / 'good/Release.xcconfig'))}")
    if not xcconfig_misses(KIT / "bad/Release.xcconfig"):
        fails.append("bad/Release.xcconfig passed the settings check")
    with tempfile.TemporaryDirectory() as t:
        g, b, unread = release_script(Path(t))
    if g != 0:
        fails.append("verify-release.sh failed the good binary")
    if b == 0:
        fails.append("verify-release.sh passed a binary signed with get-task-allow")
    if unread == 0:
        fails.append("verify-release.sh passed although codesign could not read the entitlements")
    for f in fails:
        print("FAIL", f)
    if not fails:
        print(f"OK apple kit: bad/ trips {len(EXPECT_LINT)} SwiftLint rules, the release "
              "settings check and the get-task-allow check; good/ is clean")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
