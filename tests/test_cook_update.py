#!/usr/bin/env python3
"""Tests for scripts/cook_update.py and install.sh's retired-file cleanup (v1.15.4).

    python3 tests/test_cook_update.py

Each test builds two small fake cook trees in a temp folder: the real install.sh
and cook_update.py with short file lists. No network.
"""
from __future__ import annotations

import os
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import cook_update  # noqa: E402

FILES = ["SKILL.md", "standards/a/SKILL.md", "scripts/cook_stack.py", "scripts/cook_update.py",
         # install.sh makes these executable
         "scripts/cook_cache.py", "scripts/cook_compile.py", "scripts/cook_telemetry.py",
         "scripts/check_index_routes.py"]
RETIRED = ["standards/a/refs/old.md", "agents/old.yaml"]
NOTES = """# Releases

## v1.3.0 — 2026-03-01

> Third thing.

## v1.2.0 — 2026-02-01

> Second thing.

## v1.1.0 — 2026-01-01

> First thing.
"""


def put(root: Path, rel: str, text: str) -> None:
    p = root / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text, encoding="utf-8")


def block(text: str, name: str, items: list[str]) -> str:
    body = f"{name}=(\n" + "".join(f"  {i}\n" for i in items) + ")"
    out, n = re.subn(rf"^{name}=\(\n[^)]*^\)", lambda _: body, text, flags=re.M)
    assert n == 1, name
    return out


class Update(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(prefix="cook-update-test.")
        self.addCleanup(tmp.cleanup)
        self.new, self.dest = Path(tmp.name) / "new", Path(tmp.name) / "my skills" / "cook"
        self.tree(self.new, "1.3.0")
        script = (ROOT / "install.sh").read_text(encoding="utf-8")
        put(self.new, "install.sh", block(block(script, "FILES", FILES), "RETIRED", RETIRED))
        put(self.new, "RELEASES.md", NOTES)
        self.tree(self.dest, "1.1.0")

    def tree(self, root: Path, version: str | None) -> None:
        for f in FILES:
            put(root, f, f"{f} {version}\n")
        put(root, "scripts/cook_update.py", (ROOT / "scripts/cook_update.py").read_text(encoding="utf-8"))
        if version:
            put(root, "scripts/cook_stack.py", f'COOK_VERSION = "{version}"\n')

    def run_update(self, *args: str, source: Path | None = None):
        r = subprocess.run([sys.executable, str(self.dest / "scripts/cook_update.py"),
                            "--from", str(source or self.new), *args], capture_output=True, text=True)
        return r.returncode, r.stdout, r.stderr

    def snapshot(self) -> dict[str, bytes]:
        return {str(p.relative_to(self.dest)): p.read_bytes()
                for p in self.dest.rglob("*") if p.is_file()}

    def test_updates_then_reports_up_to_date(self):
        code, out, err = self.run_update()
        self.assertEqual(code, 0, err)
        self.assertIn("cook v1.1.0 -> v1.3.0", out)
        self.assertIn("Third thing.", out)
        self.assertIn("Second thing.", out)
        self.assertNotIn("First thing.", out)
        for f in FILES:
            self.assertEqual((self.dest / f).read_bytes(), (self.new / f).read_bytes(), f)
        code, out, _ = self.run_update()
        self.assertEqual((code, out.strip()), (0, "cook is up to date (v1.3.0)."))

    def test_check_changes_nothing(self):
        put(self.dest, RETIRED[0], "old")
        before = self.snapshot()
        code, out, _ = self.run_update("--check")
        self.assertEqual(code, 0)
        self.assertIn("v1.1.0 -> v1.3.0", out)
        self.assertIn("1 retired", out)
        self.assertIn("Nothing was changed", out)
        self.assertEqual(self.snapshot(), before)

    def test_removes_retired_files_and_keeps_everything_else(self):
        for f in RETIRED:
            put(self.dest, f, "old")
        keep = ["standards/a/refs/mine.md", "telemetry/telemetry.json", ".agent-skills/routing.json"]
        for f in keep:
            put(self.dest, f, "mine")
        code, _, err = self.run_update()
        self.assertEqual(code, 0, err)
        for f in RETIRED:
            self.assertFalse((self.dest / f).exists(), f)
        self.assertFalse((self.dest / "agents").exists())   # emptied folder goes too
        for f in keep:
            self.assertEqual((self.dest / f).read_text(), "mine", f)

    def test_same_version_with_a_later_fix_still_updates(self):
        self.tree(self.dest, "1.3.0")
        put(self.dest, "standards/a/SKILL.md", "before the fix")
        code, out, err = self.run_update()
        self.assertEqual(code, 0, err)
        self.assertIn("same version", out)
        self.assertEqual((self.dest / "standards/a/SKILL.md").read_bytes(),
                         (self.new / "standards/a/SKILL.md").read_bytes())

    def test_never_downgrades(self):
        self.tree(self.dest, "1.10.0")   # newer than 1.3.0, though "1.10" sorts lower as text
        before = self.snapshot()
        code, out, _ = self.run_update()
        self.assertEqual(code, 0)
        self.assertIn("newer than the published", out)
        self.assertEqual(self.snapshot(), before)

    def test_copy_without_a_version_updates(self):
        (self.dest / "scripts/cook_stack.py").unlink()
        code, out, err = self.run_update()
        self.assertEqual(code, 0, err)
        self.assertIn("an older version -> v1.3.0", out)

    def test_incomplete_download_changes_nothing(self):
        (self.new / "standards/a/SKILL.md").unlink()
        before = self.snapshot()
        code, _, err = self.run_update()
        self.assertEqual(code, 1)
        self.assertIn("nothing was changed", err)
        self.assertEqual(self.snapshot(), before)

    def test_refuses_a_git_clone(self):
        (self.dest / ".git").mkdir()
        before = self.snapshot()
        code, _, err = self.run_update()
        self.assertEqual(code, 1)
        self.assertIn("git pull", err)
        self.assertEqual(self.snapshot(), before)

    def test_failed_download_changes_nothing(self):
        fake = self.dest.parent / "bin"
        put(fake, "curl", "#!/bin/sh\necho offline >&2\nexit 6\n")
        (fake / "curl").chmod(0o755)
        before = self.snapshot()
        r = subprocess.run([sys.executable, str(self.dest / "scripts/cook_update.py")],
                           env={**os.environ, "PATH": f"{fake}{os.pathsep}{os.environ['PATH']}"},
                           capture_output=True, text=True)
        self.assertEqual(r.returncode, 1)
        self.assertIn("nothing was changed", r.stderr)
        self.assertEqual(self.snapshot(), before)


class RealLists(unittest.TestCase):
    def test_install_lists_are_sound(self):
        files = cook_update.shell_list(ROOT, "FILES")
        retired = cook_update.shell_list(ROOT, "RETIRED")
        self.assertIn("scripts/cook_update.py", files)
        self.assertTrue(retired)
        self.assertFalse(set(files) & set(retired))
        for f in retired:
            self.assertRegex(f, r"^(agents|refs|vocab|scripts|standards|stacks|kits)/[\w./-]+$")
            self.assertNotIn("..", f)

    def test_real_version_and_notes_are_readable(self):
        self.assertRegex(cook_update.version_of(ROOT) or "", r"^\d+\.\d+\.\d+$")
        self.assertTrue(cook_update.release_notes(ROOT, "1.15.0"))


if __name__ == "__main__":
    unittest.main()
