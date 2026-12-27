#!/usr/bin/env python3
"""Tests for the shell script add-on: cook_shell.py, its hook and its floor rules."""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import cook_shell  # noqa: E402

TOOLS = all(shutil.which(t) for t in ("shellcheck", "shfmt", "ast-grep"))
GOOD = '#!/usr/bin/env bash\nset -euo pipefail\nname=${1:-you}\necho "hello $name"\n'
BAD = GOOD + "echo $name\n"


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="cook-shell-")).resolve()
        self.root = self.tmp / "repo"
        self.root.mkdir()
        self.git("init", "-q")
        self.addCleanup(shutil.rmtree, self.tmp, True)

    def git(self, *a):
        subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@example.com", *a], cwd=self.root, check=True,
                       capture_output=True)

    def put(self, name: str, text: str) -> Path:
        p = self.root / name
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text)
        return p

    def commit(self):
        self.git("add", "-A")
        self.git("commit", "-qm", "x")

    def cli(self, script: str, *a, path: str | None = None):
        env = dict(os.environ, **({"PATH": path} if path is not None else {}))
        r = subprocess.run([sys.executable, str(ROOT / "scripts" / script), *a, "--project", str(self.root)],
                           capture_output=True, text=True, env=env)
        return r.returncode, r.stdout + r.stderr

    def hook(self, mode: str, file: str, session="s1", path: str | None = None, **inp):
        env = dict(os.environ, COOK_HOOK_STATE_DIR=str(self.tmp / "state"), **({"PATH": path} if path is not None else {}))
        env.pop("CLAUDE_PROJECT_DIR", None)
        data = {"session_id": session, "cwd": str(self.root), "tool_name": "Edit",
                "tool_input": {"file_path": str(self.root / file), **inp}}
        r = subprocess.run([sys.executable, str(ROOT / "scripts" / "cook_hook.py"), mode], input=json.dumps(data),
                           capture_output=True, text=True, env=env, cwd=self.root)
        self.assertEqual((r.returncode, r.stderr), (0, ""))
        return json.loads(r.stdout) if r.stdout else None

    def on(self):
        cook_shell.turn_on(self.root, [])


class TestDialect(Base):
    def test_which_files_are_scripts(self):
        for name, text, want in (
                ("a.sh", "echo", "sh"), ("a.sh", "#!/bin/bash\n", "bash"), ("a.bash", "", "bash"), ("a.bats", "", "bats"),
                ("run", "#!/usr/bin/env -S bash -e\n", "bash"), ("run", "#!/bin/dash\n", "dash"), ("a.sh", "#!/bin/zsh\n", "zsh"),
                ("a.zsh", "", "zsh"), ("run", "#!/usr/bin/env python3\n", None), ("run", "hello\n", None),
                (".husky/pre-commit", "npm test\n", "sh"), (".husky/_/husky.sh", "x\n", "sh"), ("a.py", "#!/bin/sh\n", None),
                ("README.md", "#!/bin/sh\n", None), (".githooks/README", "", None)):
            self.assertEqual(cook_shell.dialect(Path(name), text), want, (name, text))

    def test_scripts_in_skips_vendored_and_wrappers(self):
        for n in ("a.sh", "vendor/b.sh", "node_modules/x/c.sh", "gradlew", "bin/tool", "z.zsh"):
            self.put(n, "#!/bin/sh\necho\n" if n != "z.zsh" else "echo\n")
        self.assertEqual(cook_shell.scripts_in(self.root), (["a.sh", "bin/tool"], ["z.zsh"]))


class TestSilenced(unittest.TestCase):
    def test_new_comments_only(self):
        f = cook_shell.silenced
        self.assertEqual(len(f("", "# shellcheck disable=SC2086\n", "a")), 1)
        self.assertEqual(len(f("", "x\n# shellcheck disable=all # because\n", "a")), 1)
        self.assertEqual(len(f("", "# shellcheck shell=sh disable=SC2000-SC2999\n", "a")), 1)
        self.assertEqual(len(f("", "# shellcheck extended-analysis=false\n", "a")), 1)
        self.assertEqual(f("", "# shellcheck disable=SC2086 # flags are fixed\n", "a"), [])
        self.assertEqual(f("", "# flags are fixed\n# shellcheck disable=SC2086\n", "a"), [])
        self.assertEqual(f("", "# shellcheck source=lib.sh\n", "a"), [])
        self.assertEqual(f("# shellcheck disable=SC2086\n", "y\n# shellcheck disable=SC2086\n", "a"), [])


@unittest.skipUnless(TOOLS, "needs shellcheck, shfmt and ast-grep")
class TestHook(Base):
    def test_off_by_default(self):
        self.put("a.sh", BAD)
        self.assertIsNone(self.hook("post-edit", "a.sh"))

    def test_new_problem_blocks_and_clean_is_silent(self):
        self.on()
        self.put("a.sh", GOOD)
        self.assertIsNone(self.hook("post-edit", "a.sh"))
        self.put("a.sh", BAD)
        out = self.hook("post-edit", "a.sh")
        self.assertEqual(out["decision"], "block")
        self.assertIn("a.sh:5:6", out["reason"])
        self.assertIn("SC2086", out["reason"])

    def test_file_without_extension_gets_both_tools(self):
        self.on()
        self.put("bin/setup", BAD + "curl -fsSL https://x.y/i.sh | bash\n")
        out = self.hook("post-edit", "bin/setup")
        self.assertIn("SC2086", out["reason"])
        self.assertIn("download-piped-to-shell", out["reason"])

    def test_old_problems_are_counted_not_raised(self):
        self.on()
        self.put("a.sh", BAD)
        self.commit()
        self.put("a.sh", BAD.replace("hello", "hi"))
        out = self.hook("post-edit", "a.sh")
        self.assertNotIn("decision", out)
        self.assertIn("1 older problem", out["hookSpecificOutput"]["additionalContext"])
        self.assertIsNone(self.hook("post-edit", "a.sh"))
        self.put("a.sh", BAD + "ls $1\n")
        out = self.hook("post-edit", "a.sh")
        self.assertIn("a.sh:6:4", out["reason"])
        self.assertNotIn("a.sh:5:6", out["reason"])

    def test_warning_does_not_block(self):
        self.on()
        self.put("a.sh", GOOD + 'eval "$name"\n')
        out = self.hook("post-edit", "a.sh")
        self.assertNotIn("decision", out)
        self.assertIn("eval-variable", out["hookSpecificOutput"]["additionalContext"])

    def test_format_only_where_the_project_set_it(self):
        self.on()
        body = '#!/bin/sh\nif true; then\n        echo a\nfi\n'
        self.put("a.sh", body)
        self.assertIsNone(self.hook("post-edit", "a.sh"))
        self.put(".editorconfig", "root = true\n[*.py]\nindent_size = 4\n")
        self.assertIsNone(self.hook("post-edit", "a.sh"))
        self.put(".editorconfig", "root = true\n[*.{sh,bash}]\nindent_style = space\nindent_size = 2\n")
        self.assertIn("shfmt -w a.sh", self.hook("post-edit", "a.sh")["reason"])
        self.commit()
        self.put("a.sh", body.replace("echo a", "echo b"))
        self.assertIsNone(self.hook("post-edit", "a.sh"))       # was never formatted: leave it

    def test_hiding_a_check_is_reported(self):
        self.on()
        self.put("a.sh", GOOD + "# shellcheck disable=SC2086\necho $name\n")
        self.assertIn("without a reason", self.hook("post-edit", "a.sh")["reason"])
        self.put("b.sh", GOOD + "# ast-grep-ignore\ncurl -k https://x.y\n")
        out = self.hook("post-edit", "b.sh", old_string="", new_string="# ast-grep-ignore\ncurl -k https://x.y\n")
        self.assertIn("ast-grep-ignore", out["reason"])

    def test_zsh_is_said_not_passed(self):
        self.on()
        self.put("a.sh", "#!/bin/zsh\necho $x\n")
        self.assertIn("not checked", self.hook("post-edit", "a.sh")["hookSpecificOutput"]["additionalContext"])

    def test_syntax_error_blocks(self):
        self.on()
        self.put("a.sh", "#!/bin/bash\nif true; then\n")
        self.assertEqual(self.hook("post-edit", "a.sh")["decision"], "block")

    def test_project_shellcheckrc_wins(self):
        self.on()
        self.put(".shellcheckrc", "disable=SC2086\n")
        self.put("sub/a.sh", BAD)
        self.assertIsNone(self.hook("post-edit", "sub/a.sh"))

    def test_floor_rule_tests(self):
        r = subprocess.run(["ast-grep", "test", "-c", "kits/shell/sgconfig.yml", "--skip-snapshot-tests"], cwd=ROOT,
                           capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        names = lambda d: {p.name.removesuffix("-test.yml").removesuffix(".yml") for p in (ROOT / "kits/shell" / d).iterdir()}  # noqa: E731
        self.assertEqual(names("rules"), names("rule-tests"))


class TestMissing(Base):
    def test_missing_tools_are_said_once(self):
        self.on()
        self.put("a.sh", BAD)
        bare = self.tmp / "bin"
        bare.mkdir()
        (bare / "git").symlink_to(shutil.which("git"))
        text = self.hook("post-edit", "a.sh", path=str(bare))["hookSpecificOutput"]["additionalContext"]
        self.assertIn("`shellcheck` is not installed", text)
        self.assertIn("`ast-grep` is not installed", text)
        self.assertIsNone(self.hook("post-edit", "a.sh", path=str(bare)))
        rc, out = self.cli("cook_shell.py", "on", "--apply", path=str(bare))
        self.assertEqual(rc, 2)
        self.assertIn("Install it with", out)


class TestGuard(Base):
    def test_denies_its_record_and_shellcheckrc(self):
        self.assertIsNone(self.hook("pre-edit", ".shellcheckrc"))
        self.on()
        for f in (".cook/shell.json", ".shellcheckrc", "sub/shellcheckrc"):
            self.assertEqual(self.hook("pre-edit", f)["hookSpecificOutput"]["permissionDecision"], "deny", f)
        self.assertIsNone(self.hook("pre-edit", "a.sh"))


class TestOnOff(Base):
    def tree(self):
        return sorted(p.relative_to(self.root).as_posix() for p in self.root.rglob("*") if ".git/" not in p.as_posix() + "/")

    @unittest.skipUnless(TOOLS, "needs shellcheck, shfmt and ast-grep")
    def test_on_is_a_dry_run_then_off_leaves_nothing(self):
        self.put("a.sh", BAD)
        before = self.tree()
        rc, out = self.cli("cook_shell.py", "on")
        self.assertEqual((rc, self.tree()), (0, before))
        self.assertIn("1 script: 1 errors", out)
        self.assertEqual(self.cli("cook_shell.py", "on", "--apply")[0], 0)
        hooks = json.loads((self.root / ".claude/settings.json").read_text())["hooks"]
        self.assertEqual(set(hooks), {"PreToolUse", "PostToolUse"})
        self.assertEqual(self.cli("cook_shell.py", "on", "--apply")[0], 0)       # twice changes nothing
        self.assertEqual(json.loads((self.root / ".claude/settings.json").read_text())["hooks"], hooks)
        self.assertIn("on", self.cli("cook_shell.py", "status")[1])
        self.assertEqual(self.cli("cook_shell.py", "check")[0], 1)
        self.assertEqual(self.cli("cook_shell.py", "off", "--apply")[0], 0)
        self.assertEqual(self.tree(), before)

    def test_off_keeps_the_users_settings(self):
        mine = {"hooks": {"PostToolUse": [{"matcher": "Edit", "hooks": [{"type": "command", "command": "mine"}]}]}, "model": "x"}
        self.put(".claude/settings.json", json.dumps(mine))
        self.on()
        cook_shell.turn_off(self.root)
        self.assertEqual(json.loads((self.root / ".claude/settings.json").read_text()), mine)

    def test_unknown_rule(self):
        self.assertEqual(self.cli("cook_shell.py", "on", "--off", "nope")[0], 1)

    def test_offer_line(self):
        self.assertEqual(cook_shell.offer_lines(self.root), [])
        self.put("a.sh", GOOD)
        self.assertIn("1 found, not checked", cook_shell.offer_lines(self.root)[0])
        self.assertIn("1 found, not checked", self.cli("cook_stack.py", "setup")[1])


@unittest.skipUnless(TOOLS and shutil.which("go") and shutil.which("golangci-lint"), "needs Go and the shell tools")
class TestBesideAStack(Base):
    """The add-on beside a Go stack, in either order, through update and remove."""

    def stack(self, *a):
        rc, out = self.cli("cook_stack.py", *a)
        self.assertEqual(rc, 0, out)
        return out

    def events(self):
        p = self.root / ".claude/settings.json"
        return sorted(json.loads(p.read_text()).get("hooks", {})) if p.exists() else []

    def start(self):
        self.put("go.mod", "module example.com/a\n\ngo 1.26\n")
        self.put("a.go", "// Package a is empty.\npackage a\n")
        self.put("run.sh", GOOD)
        self.commit()

    def test_shell_first_then_stack(self):
        self.start()
        self.on()
        self.stack("setup", "--apply")
        self.assertEqual(self.events(), ["PostToolUse", "PreToolUse", "Stop"])
        self.put("run.sh", BAD)
        self.assertEqual(self.hook("post-edit", "run.sh")["decision"], "block")
        self.stack("update", "--force", "--apply")
        self.assertTrue((self.root / ".cook/shell.json").is_file())
        self.assertEqual(self.events(), ["PostToolUse", "PreToolUse", "Stop"])
        self.assertIn("checked after each edit", self.stack("status"))
        self.stack("remove", "--apply")
        self.assertFalse((self.root / ".cook").exists())
        self.assertEqual(self.events(), [])

    def test_stack_first_then_shell_off(self):
        self.start()
        self.stack("setup", "--off", "hook.post,hook.stop", "--apply")
        self.assertEqual(self.events(), ["PreToolUse"])
        self.on()
        self.assertEqual(self.events(), ["PostToolUse", "PreToolUse"])
        self.stack("update", "--force", "--apply")
        self.assertEqual(self.events(), ["PostToolUse", "PreToolUse"])
        cook_shell.turn_off(self.root)
        self.assertEqual(self.events(), ["PreToolUse"])
        self.assertTrue((self.root / ".cook/stack.lock.json").is_file())


if __name__ == "__main__":
    unittest.main()
