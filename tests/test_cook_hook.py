#!/usr/bin/env python3
"""Tests for scripts/cook_hook.py (v1.7.0 Phase 2; v1.8.0 parts; v1.9.0 lock v2 + mobile). Dev tool, stdlib only.

    python3 tests/test_cook_hook.py

Each test builds a throwaway project with a fake `.cook/stack.lock.json` whose
commands are plain shell (`sh -c 'echo …; exit 1'`), feeds Claude Code hook
JSON on stdin to the real script, and checks stdout + exit code. No network.
"""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path

COOK_ROOT = Path(__file__).resolve().parents[1]
SCRIPT = COOK_ROOT / "scripts" / "cook_hook.py"
sys.path.insert(0, str(COOK_ROOT / "scripts"))

import cook_hook  # noqa: E402

ESLINT_OUT = """
/p/src/a.ts
   3:7   error    'x' is assigned a value but never used  @typescript-eslint/no-unused-vars
   5:1   warning  Unexpected console statement            no-console

✖ 2 problems (1 error, 1 warning)
"""
ESLINT_WARN_ONLY = """
/p/src/a.ts
  5:1  warning  Unexpected console statement  no-console

✖ 1 problem (0 errors, 1 warning)

ESLint found too many warnings (maximum: 0).
"""
TSC_OUT = "src/a.ts(3,7): error TS2322: Type 'string' is not assignable to type 'number'.\n"
ASTGREP_OUT = """error[no-eval]: Do not use eval.
  ┌─ src/a.ts:2:1
  │
2 │ eval(x)
  │ ^^^^^^^
warning[no-inner-html]: Avoid innerHTML.
  ┌─ src/b.ts:4:3
"""
RUFF_FULL = """F401 [*] `os` imported but unused
 --> a.py:1:8
  |
1 | import os
  |        ^^
"""

# Go output captured from go1.27.5 darwin/arm64 (2026-12-17).
GO_BUILD_OUT = """# example.com/m
./main.go:4:6: declared and not used: x
./main.go:4:14: cannot use "a" (untyped string constant) as int value in variable declaration
./main.go:5:2: undefined: undefinedFn
"""
GO_VET_TYPE_OUT = """# example.com/m
# [example.com/m]
vet: ./main.go:4:14: cannot use "a" (untyped string constant) as int value in variable declaration
"""
GO_VET_OUT = 'main.go:6:14: fmt.Printf format %d has arg "x" of wrong type string\n'
GOFMT_L_OUT = "bad.go:2:12: expected ')', found '{'\nmain.go\n"
GOFMT_D_OUT = """diff main.go.orig main.go
--- main.go.orig
+++ main.go
@@ -1,3 +1,4 @@
 package main
-func main( ) {
+
+func main() {
 }
"""
# golangci-lint v2 text output (sample).
GOLANGCI_OUT = """main.go:6:11: Error return value of `os.Remove` is not checked (errcheck)
\tos.Remove("x")
\t         ^
util.go:3:6: func `unused` is unused (unused)
func unused() {}
     ^
2 issues:
* errcheck: 1
* unused: 1
"""
# cargo check / cargo clippy -- -D warnings (sample, rustc 1.9x layout).
CARGO_OUT = """    Checking demo v0.1.0 (/p/demo)
warning: unused variable: `y`
 --> src/main.rs:2:9
  |
2 |     let y = 1;
  |         ^ help: if this is intentional, prefix it with an underscore: `_y`
  |
  = note: `#[warn(unused_variables)]` on by default

error[E0308]: mismatched types
 --> src/main.rs:3:18
  |
3 |     let x: i32 = "a";
  |            ---   ^^^ expected `i32`, found `&str`
  |            |
  |            expected due to this

For more information about this error, try `rustc --explain E0308`.
warning: `demo` (bin "demo") generated 1 warning
error: could not compile `demo` (bin "demo") due to 1 previous error; 1 warning emitted
"""
CLIPPY_OUT = """    Checking demo v0.1.0 (/p/demo)
error: this `if` has identical blocks
 --> src/main.rs:3:5
  |
3 |     if a { 1 } else { 1 }
  |     ^^^^^^^^^^^^^^^^^^^^^
  |
  = help: for further information visit https://rust-lang.github.io/rust-clippy/master/index.html#if_same_then_else
  = note: `-D clippy::if-same-then-else` implied by `-D warnings`

error: could not compile `demo` (bin "demo") due to 1 previous error
"""

# v1.9.0: real output captured on this Mac 2026-12-18 (dart 3.14.4, Apple Swift 6.3.3,
# built-in `swift format lint`, SwiftLint 0.65.0) from tiny broken projects in scratch.
# {ROOT} stands for the project folder the tool printed as an absolute path.
DART_FILE_OUT = "Analyzing a.dart...\n\n  error - a.dart:3:11 - A value of type 'String' can't be assigned to a variable of type 'int'. Try changing the type of the variable, or casting the right-hand type to 'int'. - invalid_assignment\n  error - a.dart:5:10 - The function 'undefinedFn' isn't defined. Try importing the library that defines 'undefinedFn', correcting the name to the name of an existing function, or defining a function named 'undefinedFn'. - undefined_function\nwarning - a.dart:3:7 - The value of the local variable 'x' isn't used. Try removing the variable or using it. - unused_local_variable\nwarning - a.dart:4:7 - The value of the local variable 'unused' isn't used. Try removing the variable or using it. - unused_local_variable\n\n4 issues found.\n"
DART_ALL_OUT = "Analyzing dartpkg...\n\n  error - lib/a.dart:3:11 - A value of type 'String' can't be assigned to a variable of type 'int'. Try changing the type of the variable, or casting the right-hand type to 'int'. - invalid_assignment\n  error - lib/a.dart:5:10 - The function 'undefinedFn' isn't defined. Try importing the library that defines 'undefinedFn', correcting the name to the name of an existing function, or defining a function named 'undefinedFn'. - undefined_function\nwarning - lib/a.dart:3:7 - The value of the local variable 'x' isn't used. Try removing the variable or using it. - unused_local_variable\nwarning - lib/a.dart:4:7 - The value of the local variable 'unused' isn't used. Try removing the variable or using it. - unused_local_variable\n   info - lib/b.dart:2:3 - Use 'const' for final variables initialized to a constant value. Try replacing 'final' with 'const'. - prefer_const_declarations\n\n5 issues found.\n"
DART_FMT_OUT = 'Changed lib/a.dart\nFormatted 2 files (1 changed) in 0.00 seconds.\n'
SWIFT_BUILD_OUT = '[0/1] Planning build\nBuilding for debugging...\n[0/4] Write swift-version--58304C5D6DBC2206.txt\nerror: emit-module command failed with exit code 1 (use -v to see invocation)\n[2/6] Emitting module App\n{ROOT}/Sources/App/main.swift:1:14: error: cannot convert value of type \'String\' to specified type \'Int\'\n1 | let x: Int = "a"\n  |              `- error: cannot convert value of type \'String\' to specified type \'Int\'\n2 | var unusedVar = 1\n3 | func f() {\n{ROOT}/Sources/App/main.swift:6:1: error: cannot find \'undefinedFn\' in scope\n4 |     let y = 2\n5 | }\n6 | undefinedFn()\n  | `- error: cannot find \'undefinedFn\' in scope\n7 | \n{ROOT}/Sources/App/main.swift:4:9: warning: initialization of immutable value \'y\' was never used; consider replacing with assignment to \'_\' or removing it [#no-usage]\n2 | var unusedVar = 1\n3 | func f() {\n4 |     let y = 2\n  |         `- warning: initialization of immutable value \'y\' was never used; consider replacing with assignment to \'_\' or removing it [#no-usage]\n5 | }\n6 | undefinedFn()\n'
SWIFTLINT_OUT = "Linting Swift files at paths Sources/App/Lint.swift\nLinting 'Lint.swift' (1/1)\n{ROOT}/Sources/App/Lint.swift:4:33: warning: Force Unwrapping Violation: Force unwrapping should be avoided (force_unwrapping)\n{ROOT}/Sources/App/Lint.swift:3:9: error: Identifier Name Violation: Variable name 'a' should be between 3 and 40 characters long (identifier_name)\n{ROOT}/Sources/App/Lint.swift:5:10: error: Identifier Name Violation: Variable name 'b' should be between 3 and 40 characters long (identifier_name)\n{ROOT}/Sources/App/Lint.swift:3:9: warning: Implicit Optional Initialization Violation: Optional should be implicitly initialized without nil (implicit_optional_initialization)\nDone linting! Found 4 violations, 2 serious in 1 file.\n"
SWIFT_FORMAT_OUT = 'Sources/App/Lint.swift:3:1: warning: [Indentation] unindent by 2 spaces\nSources/App/Lint.swift:4:1: warning: [Indentation] unindent by 2 spaces\nSources/App/Lint.swift:5:1: warning: [Indentation] unindent by 2 spaces\nSources/App/Lint.swift:5:8: warning: [Spacing] remove 1 space\nSources/App/main.swift:4:1: warning: [Indentation] unindent by 2 spaces\n'
# Documented formats (tools not installed on this Mac, so not captured):
# `flutter analyze` (Flutter 3.x console format), Android Gradle lint text
# output, Kotlin 2.x compiler (`e:`/`w:` lines) and Gradle's failure footer.
FLUTTER_OUT = """Analyzing app...

  error • The function 'undefinedFn' isn't defined • lib/main.dart:5:10 • undefined_function
warning • Unused import: 'dart:io' • lib/main.dart:1:8 • unused_import
   info • Use 'const' with the constructor to improve performance • lib/main.dart:9:12 • prefer_const_constructors

3 issues found. (ran in 2.1s)
"""
GRADLE_LINT_OUT = """> Task :app:lintDebug FAILED
Lint found 1 errors, 1 warnings. First failure:

app/src/main/java/com/ex/MainActivity.kt:12: Error: Missing permissions required by LocationManager.getLastKnownLocation [MissingPermission]
        locationManager.getLastKnownLocation(provider)
        ~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
app/src/main/res/layout/main.xml:7: Warning: Hardcoded string "Hello", should use @string resource [HardcodedText]

FAILURE: Build failed with an exception.

* What went wrong:
Execution failed for task ':app:lintDebug'.
> Lint found errors in the project; aborting build.

* Try:
> Run with --stacktrace option to get the stack trace.

BUILD FAILED in 14s
12 actionable tasks: 2 executed, 10 up-to-date
"""
KOTLIN_OUT = """> Task :app:compileDebugKotlin FAILED
e: file:///p/app/src/main/java/com/ex/Main.kt:12:5 Unresolved reference 'foo'.
w: file:///p/app/src/main/java/com/ex/Main.kt:3:9 Variable 'x' is never used
e: /p/app/src/Old.kt: (4, 2): Type mismatch: inferred type is String but Int was expected
"""
GRADLE_NOISE = """> Task :app:lint FAILED

FAILURE: Build failed with an exception.

* What went wrong:
Execution failed for task ':app:lint'.
> Lint found errors in the project; aborting build.

* Try:
> Run with --stacktrace option to get the stack trace.

BUILD FAILED in 9s
"""


def _go_bin() -> str | None:
    cand = os.environ.get("COOK_GO_BIN")
    if cand and (Path(cand) / "go").is_file():
        return cand
    found = shutil.which("go")
    return str(Path(found).parent) if found else None


GO_BIN = _go_bin()


class Proj:
    def __init__(self, tmp: Path, commands: dict, parts: list | None = None,
                 protected=("eslint.config.*", "tsconfig*.json"), globs=("**/*.ts", "**/*.tsx")):
        self.root = tmp
        (tmp / ".cook").mkdir(parents=True, exist_ok=True)
        parts = parts or [{"root": ".", "stack": "web", "packageManager": "npm", "commands": commands,
                           "protectedFiles": list(protected), "fileGlobs": list(globs)}]
        (tmp / ".cook" / "stack.lock.json").write_text(json.dumps({"lockVersion": 1, "parts": parts}))
        (tmp / "src").mkdir(exist_ok=True)
        (tmp / "src" / "a.ts").write_text("export const a = 1\n")


class HookTest(unittest.TestCase):
    def setUp(self):
        self._td = tempfile.TemporaryDirectory()
        self.tmp = Path(os.path.realpath(self._td.name))
        self.state = self.tmp / "_state"
        self.proj_dir = self.tmp / "proj"
        self.proj_dir.mkdir()

    def tearDown(self):
        self._td.cleanup()

    def run_hook(self, mode: str, payload, cwd: Path | None = None, env_extra=None):
        env = dict(os.environ, COOK_HOOK_STATE_DIR=str(self.state))
        env.pop("CLAUDE_PROJECT_DIR", None)
        env.update(env_extra or {})
        stdin = payload if isinstance(payload, str) else json.dumps(payload)
        p = subprocess.run([sys.executable, str(SCRIPT), mode], input=stdin, capture_output=True,
                           text=True, cwd=str(cwd or self.tmp), env=env, timeout=60)
        out = json.loads(p.stdout) if p.stdout.strip() else None
        return p.returncode, out, p.stderr

    def ev(self, event: str, file: str | None = None, tool="Edit", **kw):
        d = {"session_id": "s1", "cwd": str(self.proj_dir), "hook_event_name": event}
        if file is not None:
            d.update(tool_name=tool, tool_input={"file_path": str(self.proj_dir / file)})
        d.update(kw)
        return d

    # ---- entries
    def test_entries_shape(self):
        e = cook_hook.hook_entries()
        self.assertEqual(set(e), {"PreToolUse", "PostToolUse", "Stop"})
        for ev, groups in e.items():
            for g in groups:
                self.assertTrue(cook_hook.is_cook_entry(g))
                cmd = g["hooks"][0]["command"]
                self.assertIn('[ -f "$H" ] || exit 0', cmd)
                self.assertIn("$HOME/.claude/skills/cook/scripts/cook_hook.py", cmd)
        self.assertIn("NotebookEdit", e["PreToolUse"][0]["matcher"])
        self.assertNotIn("matcher", e["Stop"][0])
        self.assertFalse(cook_hook.is_cook_entry({"hooks": [{"type": "command", "command": "echo hi"}]}))

    def test_guard_exits_quietly_without_install(self):
        cmd = cook_hook.hook_entries()["Stop"][0]["hooks"][0]["command"]
        p = subprocess.run(["sh", "-c", cmd], input="{}", capture_output=True, text=True,
                           env=dict(os.environ, HOME=str(self.tmp)))
        self.assertEqual((p.returncode, p.stdout, p.stderr), (0, "", ""))

    # ---- globs
    def test_glob(self):
        g = cook_hook.glob_match
        self.assertTrue(g("**/*.ts", "a.ts"))
        self.assertTrue(g("**/*.ts", "src/x/y/a.ts"))
        self.assertFalse(g("**/*.ts", "src/a.tsx"))
        self.assertTrue(g("*.ts", "a.ts"))
        self.assertFalse(g("*.ts", "src/a.ts"))
        self.assertTrue(g(".cook/**", ".cook/web/floor/sgconfig.yml"))
        self.assertTrue(g(".cook/**", ".cook/stack.lock.json"))
        self.assertFalse(g(".cook/**", "cook/x"))
        self.assertTrue(g("tsconfig*.json", "tsconfig.app.json"))
        self.assertFalse(g("tsconfig*.json", "pkg/tsconfig.json"))
        self.assertTrue(g("src/**/test_*.py", "src/test_a.py"))
        self.assertTrue(g("**/*.{ts,tsx}", "a/b.tsx"))
        self.assertTrue(g(".ast-grep/", ".ast-grep/rules/x.yml"))
        self.assertTrue(g("a/**/b/*.py", "a/x/y/b/c.py"))
        self.assertFalse(g("a/**/b/*.py", "a/x/y/c.py"))

    # ---- silence
    def test_no_lock_is_silent(self):
        for mode, ev in (("pre-edit", self.ev("PreToolUse", "eslint.config.js")),
                         ("post-edit", self.ev("PostToolUse", "src/a.ts")),
                         ("stop", self.ev("Stop"))):
            self.assertEqual(self.run_hook(mode, ev), (0, None, ""))

    def test_malformed_stdin_is_silent(self):
        Proj(self.proj_dir, {"lintFile": "exit 1"})
        for mode in ("pre-edit", "post-edit", "stop"):
            for bad in ("", "not json", "[1,2]", '{"tool_input": 5}', '{"cwd": 3}'):
                rc, out, err = self.run_hook(mode, bad)
                self.assertEqual((rc, out), (0, None), (mode, bad, err))

    def test_corrupt_lock_is_silent(self):
        (self.proj_dir / ".cook").mkdir()
        (self.proj_dir / ".cook" / "stack.lock.json").write_text("{nope")
        self.assertEqual(self.run_hook("pre-edit", self.ev("PreToolUse", ".cook/x")), (0, None, ""))

    # ---- pre-edit
    def test_pre_denies_protected(self):
        Proj(self.proj_dir, {})
        rc, out, _ = self.run_hook("pre-edit", self.ev("PreToolUse", "eslint.config.js"))
        self.assertEqual(rc, 0)
        h = out["hookSpecificOutput"]
        self.assertEqual((h["hookEventName"], h["permissionDecision"]), ("PreToolUse", "deny"))
        self.assertIn("npm i -D", h["permissionDecisionReason"])

    def test_pre_denies_cook_dir_and_notebook_path(self):
        Proj(self.proj_dir, {})
        rc, out, _ = self.run_hook("pre-edit", self.ev("PreToolUse", ".cook/web/floor/sgconfig.yml", tool="Write"))
        self.assertEqual(out["hookSpecificOutput"]["permissionDecision"], "deny")
        self.assertIn("cook-owned", out["hookSpecificOutput"]["permissionDecisionReason"])
        ev = self.ev("PreToolUse")
        ev.update(tool_name="NotebookEdit", tool_input={"notebook_path": str(self.proj_dir / ".cook/a.ipynb")})
        self.assertEqual(self.run_hook("pre-edit", ev)[1]["hookSpecificOutput"]["permissionDecision"], "deny")

    def test_pre_allows_normal_and_outside(self):
        Proj(self.proj_dir, {})
        self.assertEqual(self.run_hook("pre-edit", self.ev("PreToolUse", "src/a.ts")), (0, None, ""))
        self.assertEqual(self.run_hook("pre-edit", self.ev("PreToolUse", "src/tsconfig.json")), (0, None, ""))
        ev = self.ev("PreToolUse")
        ev.update(tool_name="Edit", tool_input={"file_path": str(self.tmp / "elsewhere" / "eslint.config.js")})
        self.assertEqual(self.run_hook("pre-edit", ev), (0, None, ""))

    def test_pre_from_subdir_cwd_and_relative_path(self):
        Proj(self.proj_dir, {})
        ev = self.ev("PreToolUse", cwd=str(self.proj_dir / "src"))
        ev.update(tool_name="Edit", tool_input={"file_path": "../tsconfig.json"})
        self.assertEqual(self.run_hook("pre-edit", ev)[1]["hookSpecificOutput"]["permissionDecision"], "deny")

    def test_pre_uv_hint_and_part_routing(self):
        parts = [
            {"root": ".", "stack": "web", "packageManager": "npm", "commands": {},
             "protectedFiles": ["tsconfig*.json"], "fileGlobs": ["**/*.ts"]},
            {"root": "backend", "stack": "python", "packageManager": "uv", "commands": {},
             "protectedFiles": ["pyproject.toml"], "fileGlobs": ["**/*.py"]},
        ]
        Proj(self.proj_dir, {}, parts=parts)
        rc, out, _ = self.run_hook("pre-edit", self.ev("PreToolUse", "backend/pyproject.toml"))
        self.assertIn("uv add", out["hookSpecificOutput"]["permissionDecisionReason"])
        # root-level pyproject.toml belongs to the web part, not protected there
        self.assertEqual(self.run_hook("pre-edit", self.ev("PreToolUse", "pyproject.toml")), (0, None, ""))
        # backend/tsconfig.json routes to python part -> not protected
        self.assertEqual(self.run_hook("pre-edit", self.ev("PreToolUse", "backend/tsconfig.json")), (0, None, ""))

    # ---- post-edit
    def test_post_clean_is_silent(self):
        Proj(self.proj_dir, {"lintFile": "true", "floorFile": "true"})
        self.assertEqual(self.run_hook("post-edit", self.ev("PostToolUse", "src/a.ts")), (0, None, ""))

    def test_post_failure_blocks_with_diagnostics(self):
        (self.proj_dir / "out.txt").write_text(ESLINT_OUT)
        Proj(self.proj_dir, {"lintFile": "cat out.txt; exit 1", "floorFile": "true"})
        rc, out, _ = self.run_hook("post-edit", self.ev("PostToolUse", "src/a.ts"))
        self.assertEqual(out["decision"], "block")
        r = out["reason"]
        self.assertIn("lintFile 1 error, 1 warning", r)
        self.assertIn("/p/src/a.ts:3:7 error 'x' is assigned", r)
        self.assertIn("(no-console)", r)

    def test_post_file_arg_is_relative_and_quoted(self):
        f = self.proj_dir / "src" / "it's a.ts"
        Proj(self.proj_dir, {"lintFile": "echo src/x.ts:1:1: error got[{file}]; exit 1"})
        f.write_text("x")
        rc, out, _ = self.run_hook("post-edit", self.ev("PostToolUse", "src/it's a.ts"))
        self.assertIn("got[src/it's a.ts]", out["reason"])

    def test_post_nonmatching_file_ignored(self):
        Proj(self.proj_dir, {"lintFile": "exit 1"})
        (self.proj_dir / "README.md").write_text("x")
        self.assertEqual(self.run_hook("post-edit", self.ev("PostToolUse", "README.md")), (0, None, ""))
        (self.proj_dir / "node_modules" / "x").mkdir(parents=True)
        (self.proj_dir / "node_modules" / "x" / "i.ts").write_text("x")
        self.assertEqual(self.run_hook("post-edit", self.ev("PostToolUse", "node_modules/x/i.ts")), (0, None, ""))

    def test_post_truncates(self):
        lines = "".join(f"src/a.ts:{i}:1: error E{i} boom\n" for i in range(1, 26))
        (self.proj_dir / "out.txt").write_text(lines)
        Proj(self.proj_dir, {"lintFile": "cat out.txt; exit 1"})
        rc, out, _ = self.run_hook("post-edit", self.ev("PostToolUse", "src/a.ts"))
        body = out["reason"].splitlines()
        self.assertEqual(len(body), 1 + 10 + 1)
        self.assertEqual(body[-1], "…and 15 more")

    def test_post_strips_ansi_and_unparsed_fallback(self):
        Proj(self.proj_dir, {"lintFile": "printf '\\033[31mSomething odd\\033[0m\\n'; exit 3"})
        rc, out, _ = self.run_hook("post-edit", self.ev("PostToolUse", "src/a.ts"))
        self.assertIn("Something odd", out["reason"])
        self.assertNotIn("\x1b", out["reason"])

    def test_post_missing_tool_notes_once_never_blocks(self):
        Proj(self.proj_dir, {"lintFile": "definitely-not-a-tool-xyz {file}"})
        rc, out, _ = self.run_hook("post-edit", self.ev("PostToolUse", "src/a.ts"))
        self.assertEqual(rc, 0)
        self.assertNotIn("decision", out)
        self.assertIn("not installed", out["hookSpecificOutput"]["additionalContext"])
        self.assertEqual(self.run_hook("post-edit", self.ev("PostToolUse", "src/a.ts")), (0, None, ""))

    def test_post_timeout_notes(self):
        old = cook_hook.POST_TIMEOUT
        Proj(self.proj_dir, {"lintFile": "sleep 5"})
        cook_hook.POST_TIMEOUT = 1
        try:
            t = time.time()
            res = cook_hook.run_command("lintFile", "sleep 5", self.proj_dir, dict(os.environ), 1)
            self.assertTrue(res.timed_out)
            self.assertLess(time.time() - t, 4)
            self.assertFalse(res.failed)
        finally:
            cook_hook.POST_TIMEOUT = old

    def test_post_eslint_ignored_file_is_clean(self):
        (self.proj_dir / "out.txt").write_text(
            "\n/p/src/a.ts\n  0:0  warning  File ignored because of a matching ignore pattern. "
            "Use \"--no-ignore\" to disable file ignore settings or use \"--no-warn-ignored\" to suppress "
            "this warning\n\n✖ 1 problem (0 errors, 1 warning)\n\nESLint found too many warnings (maximum: 0).\n")
        Proj(self.proj_dir, {"lintFile": "cat out.txt; exit 1"})
        self.assertEqual(self.run_hook("post-edit", self.ev("PostToolUse", "src/a.ts")), (0, None, ""))

    @unittest.skipUnless(shutil.which("go"), "no Go toolchain")
    def test_post_go_file_left_out_of_the_build(self):
        other = "windows" if sys.platform != "win32" else "linux"
        parts = [{"root": ".", "stack": "go", "commands": {"lintFile": "true"}, "protectedFiles": [],
                  "fileGlobs": ["**/*.go"]}]
        Proj(self.proj_dir, {}, parts=parts)
        for name, text in (("go.mod", "module example.com/a\n\ngo 1.21\n"), ("a.go", "package a\n"),
                           ("tagged.go", "//go:build integration\n\npackage a\n"), (f"b_{other}.go", "package a\n"),
                           ("on.go", "//go:build !integration\n\npackage a\n")):
            (self.proj_dir / name).write_text(text)
        for name in ("a.go", "on.go"):
            self.assertEqual(self.run_hook("post-edit", self.ev("PostToolUse", name)), (0, None, ""))
        for name in ("tagged.go", f"b_{other}.go"):
            rc, out, _ = self.run_hook("post-edit", self.ev("PostToolUse", name))
            self.assertNotIn("decision", out)
            self.assertIn(f"{name} was not checked", out["hookSpecificOutput"]["additionalContext"])
            self.assertEqual(self.run_hook("post-edit", self.ev("PostToolUse", name)), (0, None, ""))
        (self.proj_dir / ".golangci.yml").write_text("run:\n  build-tags: [integration]\n")
        ev = self.ev("PostToolUse", "tagged.go", session_id="s2")
        self.assertEqual(self.run_hook("post-edit", ev), (0, None, ""))

    # ---- stop
    def _dirty(self):
        self.run_hook("post-edit", self.ev("PostToolUse", "src/a.ts"))

    def test_stop_never_blocks_and_splits_warnings(self):
        (self.proj_dir / "lint.txt").write_text(ESLINT_WARN_ONLY)
        (self.proj_dir / "tsc.txt").write_text(TSC_OUT)
        (self.proj_dir / "sg.txt").write_text(ASTGREP_OUT)
        Proj(self.proj_dir, {"lintFile": "true", "typecheck": "cat tsc.txt; exit 2",
                             "lint": "cat lint.txt; exit 1", "floor": "cat sg.txt; exit 1", "test": "exit 1"})
        self._dirty()
        rc, out, _ = self.run_hook("stop", self.ev("Stop", stop_hook_active=False))
        self.assertEqual(rc, 0)
        self.assertNotIn("decision", out)
        msg = out["systemMessage"]
        self.assertIn("typecheck 1 error", msg)
        self.assertIn("lint 1 warning", msg)
        self.assertNotIn("lint 1 error", msg)
        self.assertIn("floor 1 error, 1 warning", msg)
        self.assertIn("total 2 errors, 2 warnings", msg)
        self.assertIn("src/a.ts:2:1 error Do not use eval. (no-eval)", msg)
        self.assertNotIn("test", msg.split("\n")[0])

    def test_stop_only_after_edits_and_clean_silent(self):
        Proj(self.proj_dir, {"lintFile": "true", "typecheck": "exit 1"})
        self.assertEqual(self.run_hook("stop", self.ev("Stop")), (0, None, ""))  # nothing edited
        self._dirty()
        self.assertIn("systemMessage", self.run_hook("stop", self.ev("Stop"))[1])
        self.assertEqual(self.run_hook("stop", self.ev("Stop")), (0, None, ""))  # dirty cleared
        Proj(self.proj_dir, {"lintFile": "true", "typecheck": "true", "lint": "true"})
        self._dirty()
        self.assertEqual(self.run_hook("stop", self.ev("Stop")), (0, None, ""))

    def test_stop_hook_active_skips(self):
        Proj(self.proj_dir, {"lintFile": "true", "typecheck": "exit 1"})
        self._dirty()
        self.assertEqual(self.run_hook("stop", self.ev("Stop", stop_hook_active=True)), (0, None, ""))

    def test_stop_missing_tool_reported_not_blocking(self):
        Proj(self.proj_dir, {"lintFile": "true", "typecheck": "no-such-tsc-xyz --noEmit"})
        self._dirty()
        rc, out, _ = self.run_hook("stop", self.ev("Stop"))
        self.assertIn("typecheck skipped (no-such-tsc-xyz not installed)", out["systemMessage"])

    def test_stop_truncates(self):
        (self.proj_dir / "t.txt").write_text("".join(f"src/a.ts({i},1): error TS1: e\n" for i in range(1, 31)))
        Proj(self.proj_dir, {"lintFile": "true", "typecheck": "cat t.txt; exit 2"})
        self._dirty()
        msg = self.run_hook("stop", self.ev("Stop"))[1]["systemMessage"].splitlines()
        self.assertEqual(len(msg), 12)
        self.assertEqual(msg[-1], "…and 20 more")

    def test_stop_force_env(self):
        Proj(self.proj_dir, {"typecheck": "exit 1"})
        out = self.run_hook("stop", self.ev("Stop"), env_extra={"COOK_HOOK_STOP_ALWAYS": "1"})[1]
        self.assertIn("typecheck", out["systemMessage"])

    def test_stop_drops_vendored_findings(self):
        (self.proj_dir / "sg.txt").write_text(
            "error[no-eval]: x\n  \u250c\u2500 node_modules/a/b.js:1:1\n"
            "error[no-eval]: y\n  \u250c\u2500 .venv/lib/c.py:2:1\n")
        Proj(self.proj_dir, {"lintFile": "true", "floor": "cat sg.txt; exit 1"})
        self._dirty()
        self.assertEqual(self.run_hook("stop", self.ev("Stop")), (0, None, ""))

    # ---- duplicate findings (lint vs floor) and old uv
    SG_JWT = ("error[jwt-decode-unverified]: Verify the signature.\n  \u250c\u2500 a.py:3:1\n"
              "error[subprocess-needs-timeout]: Add a timeout.\n  \u250c\u2500 a.py:3:1\n")
    SG_JWT_FLOOR = "error[jwt-decode-unverified]: Verify the signature.\n  \u250c\u2500 a.py:3:1\n"

    def _py(self, cmds):
        Proj(self.proj_dir, cmds, globs=("**/*.py",))
        (self.proj_dir / "a.py").write_text("x = 1\n")

    def test_post_dedupes_same_rule_same_line(self):
        (self.proj_dir / "lint.txt").write_text(self.SG_JWT + "garbled thing we cannot parse\n")
        (self.proj_dir / "floor.txt").write_text(self.SG_JWT_FLOOR)
        self._py({"lintFile": "cat lint.txt; exit 1", "floorFile": "cat floor.txt; exit 1"})
        r = self.run_hook("post-edit", self.ev("PostToolUse", "a.py"))[1]["reason"]
        self.assertEqual(r.count("jwt-decode-unverified"), 1)
        self.assertIn("(subprocess-needs-timeout)", r)  # different rule, same line: kept
        self.assertIn("lintFile 1 error; floorFile 1 error", r)

    def test_post_all_dupes_lint_not_counted(self):
        (self.proj_dir / "floor.txt").write_text(self.SG_JWT_FLOOR)
        self._py({"lintFile": "cat floor.txt; exit 1", "floorFile": "cat floor.txt; exit 1"})
        r = self.run_hook("post-edit", self.ev("PostToolUse", "a.py"))[1]["reason"]
        self.assertEqual(r.count("jwt-decode-unverified"), 1)
        self.assertNotIn("lintFile", r)
        self.assertIn("floorFile 1 error", r)

    def test_dedupe_is_conservative(self):
        k = cook_hook.diag_key
        self.assertEqual(k("a.py:3:1 error Verify. (jwt-decode-unverified)"), ("a.py", "3", "1", "jwt-decode-unverified"))
        self.assertEqual(k("a.py:1:8 error F401 `os` imported but unused"), ("a.py", "1", "8", "F401"))
        self.assertEqual(k("src/a.ts:3:7 error TS2322: Type"), ("src/a.ts", "3", "7", "TS2322"))
        self.assertIsNone(k("src/a.ts:1:1 error boom"))   # no rule id
        self.assertIsNone(k("garbled thing we cannot parse"))
        lint = cook_hook.Result("lint", "x", rc=1, diags=[
            ("error", "garbled thing we cannot parse"), ("error", "src/a.ts:1:1 error boom"),
            ("error", "a.py:3:1 error A (r1)"), ("error", "a.py:3:2 error A (r1)"), ("error", "a.py:3:1 error B (r2)")])
        floor = cook_hook.Result("floor", "y", rc=1, diags=[
            ("error", "garbled thing we cannot parse"), ("error", "src/a.ts:1:1 error boom"),
            ("warning", "a.py:3:1 warning A (r1)")])
        cook_hook.dedupe(lint, floor)
        self.assertEqual([t for _, t in lint.diags], ["garbled thing we cannot parse", "src/a.ts:1:1 error boom",
                                                       "a.py:3:2 error A (r1)", "a.py:3:1 error B (r2)"])
        self.assertTrue(lint.failed)

    def test_stop_dedupes_and_counts(self):
        (self.proj_dir / "lint.txt").write_text(self.SG_JWT)
        (self.proj_dir / "floor.txt").write_text(self.SG_JWT_FLOOR)
        self._py({"lintFile": "true", "lint": "cat lint.txt; exit 1", "floor": "cat floor.txt; exit 1"})
        self.run_hook("post-edit", self.ev("PostToolUse", "a.py"))
        msg = self.run_hook("stop", self.ev("Stop"))[1]["systemMessage"]
        self.assertEqual(msg.count("jwt-decode-unverified"), 1)
        self.assertIn("lint 1 error; floor 1 error (total 2 errors)", msg)

    def test_old_uv_notes_once_never_blocks(self):
        uv = ("printf 'error: Required uv version `>=0.13` does not match the running version `0.11.31`\\n'; exit 2")
        self._py({"lintFile": uv, "floorFile": uv, "lint": uv, "floor": uv})
        rc, out, _ = self.run_hook("post-edit", self.ev("PostToolUse", "a.py"))
        self.assertEqual(rc, 0)
        self.assertNotIn("decision", out)
        ctx = out["hookSpecificOutput"]["additionalContext"]
        self.assertEqual(ctx, "cook: this project needs uv >= 0.13; run `uv self update`.")
        self.assertEqual(self.run_hook("post-edit", self.ev("PostToolUse", "a.py")), (0, None, ""))
        self.assertEqual(self.run_hook("stop", self.ev("Stop")), (0, None, ""))  # already noted this session
        self.assertIn("uv >= 0.13", self.run_hook("stop", dict(self.ev("Stop"), session_id="s2"),
                                                   env_extra={"COOK_HOOK_STOP_ALWAYS": "1"})[1]["systemMessage"])

    # ---- parser
    def test_parse_formats(self):
        d, _ = cook_hook.parse(RUFF_FULL)
        self.assertEqual(d, [("error", "a.py:1:8 error F401 `os` imported but unused")])
        d, _ = cook_hook.parse("a.py:1:8: F401 [*] `os` imported but unused\nFound 1 error.\n")
        self.assertEqual(len(d), 1)
        d, _ = cook_hook.parse("Would reformat: a.py\n1 file would be reformatted\n")
        self.assertEqual(d[0][0], "error")
        d, _ = cook_hook.parse("unformatted: File would be reformatted\n --> a.py:2:1\n  |\n1 file would be reformatted\n")
        self.assertEqual(d, [("error", "a.py:2:1 error unformatted File would be reformatted")])
        d, _ = cook_hook.parse("error[invalid-assignment]: Object of type `str` is not assignable\n --> a.py:3:5\n")
        self.assertEqual(d, [("error", "a.py:3:5 error Object of type `str` is not assignable (invalid-assignment)")])

    # ---- v1.8.0: Go / Rust diagnostics (real go1.27 output captured 2026-12-17)
    def test_parse_go_build_and_vet(self):
        d, _ = cook_hook.parse(GO_BUILD_OUT)
        self.assertEqual(d, [
            ("error", "./main.go:4:6 error declared and not used: x"),
            ("error", "./main.go:4:14 error cannot use \"a\" (untyped string constant) as int value in variable declaration"),
            ("error", "./main.go:5:2 error undefined: undefinedFn")])
        d, _ = cook_hook.parse(GO_VET_TYPE_OUT)  # "vet: " prefix on type errors
        self.assertEqual(d, [("error", "./main.go:4:14 error cannot use \"a\" (untyped string constant) as int value "
                                       "in variable declaration")])
        d, _ = cook_hook.parse(GO_VET_OUT)
        self.assertEqual(d, [("error", "main.go:6:14 error fmt.Printf format %d has arg \"x\" of wrong type string")])
        d, _ = cook_hook.parse(GOLANGCI_OUT)
        self.assertEqual(d, [("error", "main.go:6:11 error Error return value of `os.Remove` is not checked (errcheck)"),
                             ("error", "util.go:3:6 error func `unused` is unused (unused)")])

    def test_gofmt_output_is_readable(self):
        for cmd in ("gofmt -l .", "sh -c 'gofmt -d .'"):
            out = GOFMT_L_OUT if "-l" in cmd else GOFMT_D_OUT
            res = cook_hook.run_command("lint", f"cat out.txt; exit 1 # {cmd}", self._write("out.txt", out),
                                        dict(os.environ), 10)
            texts = [t for _, t in res.diags]
            self.assertIn("main.go: not formatted (run `gofmt -w main.go`)", texts, cmd)
            self.assertTrue(res.failed)
            if "-l" in cmd:
                self.assertIn("bad.go:2:12 error expected ')', found '{'", texts)
            else:
                self.assertEqual(len(texts), 1)  # diff hunks are not findings
        # without gofmt in the command, a bare name is not turned into a finding
        self.assertEqual(cook_hook.parse("main.go\n")[0], [])

    def test_parse_cargo_and_clippy(self):
        d, _ = cook_hook.parse(CARGO_OUT)
        self.assertEqual(d, [
            ("warning", "src/main.rs:2:9 warning unused variable: `y`"),
            ("error", "src/main.rs:3:18 error mismatched types (E0308)")])
        d, _ = cook_hook.parse(CLIPPY_OUT)
        self.assertEqual(d, [("error", "src/main.rs:3:5 error this `if` has identical blocks")])
        # only a tally, no located finding: fall back to raw lines, still an error
        res = cook_hook.run_command("lint", "printf 'error: could not compile `x` (bin \"x\")\\n'; exit 101",
                                    self.tmp, dict(os.environ), 10)
        self.assertTrue(res.failed)
        self.assertEqual(res.diags, [("error", "error: could not compile `x` (bin \"x\")")])

    def _write(self, name: str, text: str) -> Path:
        (self.tmp / name).write_text(text)
        return self.tmp

    @unittest.skipUnless(GO_BIN, "no Go toolchain (set COOK_GO_BIN)")
    def test_real_go_tools(self):
        mod = self.tmp / "gomod"
        mod.mkdir()
        (mod / "go.mod").write_text("module example.com/m\n\ngo 1.22\n")
        (mod / "main.go").write_text('package main\nfunc main( ) {\n\tundefinedFn()\n}\n')
        env = dict(os.environ, PATH=GO_BIN + os.pathsep + os.environ.get("PATH", ""), GOTOOLCHAIN="local",
                   GOPROXY="off", GOFLAGS="-mod=mod", GOCACHE=str(self.tmp / "gocache"), GOPATH=str(self.tmp / "gp"))
        res = cook_hook.run_command("typecheck", "go build ./...", mod, env, 120)
        self.assertTrue(res.failed)
        self.assertEqual([t for _, t in res.diags], ["./main.go:3:2 error undefined: undefinedFn"])
        res = cook_hook.run_command("lint", "go vet ./...", mod, env, 120)
        self.assertIn("./main.go:3:2 error undefined: undefinedFn", [t for _, t in res.diags])
        chk = 'out=$(gofmt -l .); [ -z "$out" ] || { echo "$out"; exit 1; }'
        res = cook_hook.run_command("lint", chk, mod, env, 60)
        self.assertEqual(res.diags, [("error", "main.go: not formatted (run `gofmt -w main.go`)")])

    # ---- v1.8.0: repo identity (E4)
    def _git(self, d: Path, *args):
        subprocess.run(["git", "-C", str(d), "-c", "user.name=t", "-c", "user.email=t@t", "-c", "commit.gpgsign=false",
                        *args], check=True, capture_output=True)

    def test_repo_id(self):
        plain = self.tmp / "plain"
        plain.mkdir()
        rid = cook_hook.repo_id(plain)
        self.assertRegex(rid, r"^path:[0-9a-f]{16}$")
        self.assertEqual(rid, cook_hook.repo_id(plain))
        self.assertNotEqual(rid, cook_hook.repo_id(self.proj_dir))
        a = self.tmp / "a"
        a.mkdir()
        self._git(a, "init", "-q")
        self.assertTrue(cook_hook.repo_id(a).startswith("path:"))  # no commits yet
        self._git(a, "commit", "-q", "--allow-empty", "-m", "root")
        ida = cook_hook.repo_id(a)
        self.assertRegex(ida, r"^git:[0-9a-f]{16}$")
        self._git(a, "commit", "-q", "--allow-empty", "-m", "second")
        self.assertEqual(cook_hook.repo_id(a), ida)  # later commits do not change it
        subprocess.run(["git", "clone", "-q", str(a), str(self.tmp / "clone")], check=True, capture_output=True)
        self.assertEqual(cook_hook.repo_id(self.tmp / "clone"), ida)
        (a / "sub").mkdir()
        self.assertEqual(cook_hook.repo_id(a / "sub"), ida)
        b = self.tmp / "b"
        b.mkdir()
        self._git(b, "init", "-q")
        self._git(b, "commit", "-q", "--allow-empty", "-m", "other")
        self.assertNotEqual(cook_hook.repo_id(b), ida)
        self.assertTrue(cook_hook.repo_id(self.tmp / "missing").startswith("path:"))

    def test_repo_id_cached_once_per_session(self):
        calls = []
        real = cook_hook.repo_ids
        ids = {"git": "git:abc", "path": "path:def", "shallow": False}
        old_env = os.environ.get("COOK_HOOK_STATE_DIR")
        os.environ["COOK_HOOK_STATE_DIR"] = str(self.state)
        cook_hook.repo_ids = lambda r: calls.append(r) or ids
        try:
            for _ in range(3):
                self.assertEqual(cook_hook.session_repo_ids(self.proj_dir, "s1"), ids)
            self.assertEqual(len(calls), 1)
            cook_hook.session_repo_ids(self.proj_dir, "s2")
            self.assertEqual(len(calls), 2)
        finally:
            cook_hook.repo_ids = real
            if old_env is None:
                os.environ.pop("COOK_HOOK_STATE_DIR", None)
            else:
                os.environ["COOK_HOOK_STATE_DIR"] = old_env

    # ---- v1.8.0: parts, .cook protection per part root, custom parts
    def _mixed(self, repo_id: str | None = "auto", part_repo: str | None = None, backend_cmds=None):
        """React frontend/ (cook web part) + Go backend/ (custom part)."""
        web = {"root": "frontend", "stack": "web", "source": "cook", "packageManager": "pnpm",
               "commands": {"lintFile": "true", "typecheck": "echo web-ran > ../web.ran; true"},
               "protectedFiles": ["eslint.config.*", "tsconfig*.json"], "fileGlobs": ["**/*.ts", "**/*.tsx"]}
        go = {"root": "backend", "stack": "custom-backend", "source": "custom", "stackVersion": "custom",
              "customStack": ".cook/stacks/backend/stack.json", "language": "go",
              "commands": backend_cmds or {"lintFile": "touch ../go.ran; echo 'main.go:1:1: bad thing'; exit 1",
                                           "typecheck": "touch ../go.ran; echo './main.go:2:3: undefined: x'; exit 1",
                                           "test": "touch ../test.ran; exit 1"},
              "protectedFiles": [".golangci.yml", "go.mod"], "fileGlobs": ["**/*.go"]}
        if part_repo:
            go["repoId"] = part_repo
        lock = {"lockVersion": 1, "parts": [web, go]}
        if repo_id == "auto":
            repo_id = cook_hook.repo_id(self.proj_dir)
        if repo_id:
            lock["repoId"] = repo_id
        (self.proj_dir / ".cook").mkdir(exist_ok=True)
        (self.proj_dir / ".cook" / "stack.lock.json").write_text(json.dumps(lock))
        for d, f in (("frontend/src", "a.tsx"), ("backend", "main.go")):
            (self.proj_dir / d).mkdir(parents=True, exist_ok=True)
            (self.proj_dir / d / f).write_text("x\n")
        return lock

    def test_pre_denies_cook_dir_under_part_root(self):
        self._mixed()
        for f in ("frontend/.cook/web/base/tsconfig.json", ".cook/stacks/backend/stack.json",
                  ".cook/stack.lock.json", "backend/.cook/x"):
            out = self.run_hook("pre-edit", self.ev("PreToolUse", f))[1]
            self.assertEqual(out["hookSpecificOutput"]["permissionDecision"], "deny", f)
            self.assertIn(f"`{f}` is cook-owned", out["hookSpecificOutput"]["permissionDecisionReason"])
        for f in ("frontend/src/a.tsx", "backend/main.go", "frontend/cook/x", "docs/.cook-notes"):
            self.assertEqual(self.run_hook("pre-edit", self.ev("PreToolUse", f)), (0, None, ""), f)

    def test_pre_custom_part_protected_files(self):
        self._mixed()
        r = self.run_hook("pre-edit", self.ev("PreToolUse", "backend/.golangci.yml"))[1]
        reason = r["hookSpecificOutput"]["permissionDecisionReason"]
        self.assertIn("custom cook stack for `backend`", reason)
        self.assertNotIn("security floor", reason)
        r = self.run_hook("pre-edit", self.ev("PreToolUse", "backend/go.mod"))[1]
        self.assertIn("go get", r["hookSpecificOutput"]["permissionDecisionReason"])
        r = self.run_hook("pre-edit", self.ev("PreToolUse", "frontend/tsconfig.json"))[1]
        self.assertIn("cook stack `web`", r["hookSpecificOutput"]["permissionDecisionReason"])
        self.assertIn("pnpm add -D", r["hookSpecificOutput"]["permissionDecisionReason"])
        # a go.mod at the repo root is outside every part: allowed
        self.assertEqual(self.run_hook("pre-edit", self.ev("PreToolUse", "go.mod")), (0, None, ""))

    def test_edit_that_hides_a_check_is_reported(self):
        """A comment can hide a floor finding or skip a Go file, so the hook reports new ones."""
        Proj(self.proj_dir, {}, parts=[
            {"root": ".", "stack": "go", "commands": {"lintFile": "true", "floorFile": "true"},
             "protectedFiles": [], "fileGlobs": ["**/*.go"]}])
        f = self.proj_dir / "a.go"
        gen = "// Code generated by hand. DO NOT EDIT.\n\npackage a\n"
        ign = "x()  // ast-grep-ignore"

        def post(tool="Edit", response=None, **inp):
            e = self.ev("PostToolUse", "a.go", tool=tool)
            e["tool_input"].update(inp)
            if response:
                e["tool_response"] = response
            return self.run_hook("post-edit", e)[1]
        f.write_text("package a\n")
        out = post(old_string="x()", new_string=ign)
        self.assertEqual(out["decision"], "block")
        self.assertIn("security floor", out["reason"])
        self.assertIn("a.go", out["reason"])
        self.assertIn("security floor", post("MultiEdit", edits=[{"old_string": "x()", "new_string": ign}])["reason"])
        self.assertIn("skips the whole file", post("Write", content=gen)["reason"])
        # Not new, or removed: silent.
        self.assertIsNone(post(old_string=ign, new_string="y(); " + ign))
        self.assertIsNone(post(old_string=ign, new_string="x()"))
        self.assertIsNone(post("Write", response={"originalFile": gen}, content=gen + "// more\n"))
        self.assertIsNone(post("Write", content="package a\n"))
        # A committed comment is not new either.
        git = lambda *a: subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@example.com", *a],
                                        cwd=self.proj_dir, check=True, capture_output=True)
        f.write_text(gen)
        git("init", "-q"); git("add", "a.go"); git("commit", "-qm", "x")
        self.assertIsNone(post("Write", content=gen + "// more\n"))
        # No floor in this part: nothing to hide from.
        Proj(self.proj_dir, {}, parts=[{"root": ".", "stack": "custom-x", "commands": {"lintFile": "true"},
                                        "protectedFiles": [], "fileGlobs": ["**/*.go"]}])
        self.assertIsNone(post(old_string="x()", new_string=ign))

    def rust(self, off=(), commands=None):
        Proj(self.proj_dir, {}, parts=[{
            "root": ".", "stack": "rust", "packageManager": "cargo", "off": list(off), "protectedFiles": ["Cargo.lock"],
            "fileGlobs": ["**/*.rs"], "commands": commands or {"lint": "true"}}])

    def test_rust_lint_levels_are_guarded_but_the_rest_of_cargo_toml_is_not(self):
        toml = '[dependencies]\nserde = "1"\n\n[lints.clippy]\npanic = "warn"  # why\nunwrap_used = "warn"\n'
        self.rust()
        f = self.proj_dir / "Cargo.toml"
        f.write_text(toml)

        def pre(tool="Edit", **inp):
            e = self.ev("PreToolUse", "Cargo.toml", tool=tool)
            e["tool_input"].update(inp)
            out = self.run_hook("pre-edit", e)[1]
            return out and out["hookSpecificOutput"]["permissionDecisionReason"]
        loosen = {"old_string": 'panic = "warn"', "new_string": 'panic = "allow"'}
        for why in (pre(**loosen), pre("MultiEdit", edits=[loosen]), pre("Write", content='[dependencies]\n'),
                    pre(old_string="[lints.clippy]", new_string="[metadata]"),
                    pre("Write", content=toml.replace("[lints.clippy]", '[lints.clippy]\ntodo = "allow"'))):
            self.assertIn("lint levels", why or "allowed")
        self.assertIsNone(pre(old_string='serde = "1"', new_string='serde = "1"\nrand = "0.10"'))
        self.assertIsNone(pre("Write", content='[package]\nname = "x"\n[lints.clippy]\nunwrap_used="warn"\npanic = "warn"\n'))
        f.write_text('[workspace]\n[lints]\nworkspace = true\n')
        self.assertIn("lint levels", pre(old_string="workspace = true", new_string="workspace = false"))
        self.rust(off=["guard.configs"])
        self.assertIsNone(pre(old_string="workspace = true", new_string="workspace = false"))

    def test_rust_silenced_lints_are_reported_once_new(self):
        self.rust()
        (self.proj_dir / "a.rs").write_text("fn a() {}\n")

        def post(old, new):
            e = self.ev("PostToolUse", "a.rs")
            e["tool_input"].update(old_string=old, new_string=new)
            out = self.run_hook("post-edit", e)[1]
            return out["reason"] if out else ""
        self.assertIn("file-wide", post("x", "#![allow(dead_code)]\nx"))
        self.assertIn("without a reason", post("x", "#[allow(clippy::panic)]\nx"))
        self.assertIn("without a reason", post("x", "#[expect(\n    clippy::panic,\n    clippy::todo\n)]\nx"))
        self.assertEqual(post("x", '#[expect(clippy::panic, reason = "a (checked) [case]")]\nx'), "")
        self.assertEqual(post("#[allow(dead_code)] x", "#[allow(dead_code)] y"), "")

    def test_rust_file_check_uses_its_crates_edition(self):
        self.rust(commands={"lintFile": "echo '--> <stdin>:3:4'; echo 'error: edition {edition}' ; echo ' --> <stdin>:3:4'; exit 1"})
        (self.proj_dir / "Cargo.toml").write_text('[workspace]\nmembers = ["old"]\n')
        (self.proj_dir / "old" / "src").mkdir(parents=True)
        (self.proj_dir / "old" / "Cargo.toml").write_text('[package]\nname = "old"\nedition = "2018"\n')
        (self.proj_dir / "old" / "src" / "a.rs").write_text("")
        out = self.run_hook("post-edit", self.ev("PostToolUse", "old/src/a.rs"))[1]
        self.assertIn("old/src/a.rs:3:4 error edition 2018", out["reason"])

    def test_rust_stop_compiles_once_and_names_a_missing_tool(self):
        (self.proj_dir / "bin").mkdir()
        cargo = self.proj_dir / "bin" / "cargo"
        cargo.write_text('#!/bin/sh\necho "$1" >> ran\n'
                         "echo \"error: 'cargo-clippy' is not installed for the toolchain 'stable'\"; exit 1\n")
        cargo.chmod(0o755)
        self.rust(commands={"typecheck": "cargo check", "lint": "cargo clippy"})
        out = self.run_hook("stop", self.ev("Stop"), env_extra={
            "COOK_HOOK_STOP_ALWAYS": "1", "PATH": f"{cargo.parent}:/usr/bin:/bin"})[1]
        self.assertIn("lint skipped (cargo-clippy not installed)", out["systemMessage"])
        self.assertEqual((self.proj_dir / "ran").read_text(), "clippy\n")

    def test_custom_part_runs_in_its_own_repo(self):
        self._mixed()
        out = self.run_hook("post-edit", self.ev("PostToolUse", "backend/main.go"))[1]
        self.assertEqual(out["decision"], "block")
        self.assertIn("cook: main.go — lintFile 1 error", out["reason"])
        self.assertIn("main.go:1:1 error bad thing", out["reason"])
        self.assertNotIn("floorFile", out["reason"])
        self.run_hook("post-edit", self.ev("PostToolUse", "frontend/src/a.tsx"))
        msg = self.run_hook("stop", self.ev("Stop"))[1]["systemMessage"]
        self.assertIn("backend:typecheck 1 error", msg)
        self.assertIn("./main.go:2:3 error undefined: x", msg)
        self.assertNotIn("floor", msg)
        self.assertFalse((self.proj_dir / "test.ran").exists())  # hooks never run tests (D4)
        self.assertTrue((self.proj_dir / "web.ran").exists())
        st = json.loads(next(self.state.glob("*.json")).read_text())
        self.assertEqual(st["repoIds"], {"session": "s1", "ids": cook_hook.repo_ids(self.proj_dir)})

    def test_custom_part_part_level_repo_id(self):
        self._mixed(repo_id=None, part_repo=cook_hook.repo_id(self.proj_dir))
        self.assertEqual(self.run_hook("post-edit", self.ev("PostToolUse", "backend/main.go"))[1]["decision"], "block")

    def test_custom_part_from_other_repo_is_refused(self):
        for lock_id, part_id in (("git:0000000000000000", None), (None, None), ("auto", "git:1111111111111111")):
            with self.subTest(lock=lock_id, part=part_id):
                for f in ("go.ran", "web.ran"):
                    (self.proj_dir / f).unlink(missing_ok=True)
                for f in self.state.glob("*.json") if self.state.is_dir() else []:
                    f.unlink()
                self._mixed(repo_id=lock_id, part_repo=part_id)
                rc, out, _ = self.run_hook("post-edit", self.ev("PostToolUse", "backend/main.go"))
                self.assertEqual(rc, 0)
                self.assertEqual(out, {"hookSpecificOutput": {"hookEventName": "PostToolUse",
                                                              "additionalContext": cook_hook.WRONG_REPO_NOTE}})
                self.assertEqual(self.run_hook("post-edit", self.ev("PostToolUse", "backend/main.go")), (0, None, ""))
                self.assertFalse((self.proj_dir / "go.ran").exists())
                # the cook part keeps working, the note is not repeated, custom commands never run
                self.run_hook("post-edit", self.ev("PostToolUse", "frontend/src/a.tsx"))
                self.assertEqual(self.run_hook("stop", self.ev("Stop"),
                                               env_extra={"COOK_HOOK_STOP_ALWAYS": "1"}), (0, None, ""))
                self.assertTrue((self.proj_dir / "web.ran").exists())
                self.assertFalse((self.proj_dir / "go.ran").exists())
                # a new session gets the note once, from Stop
                msg = self.run_hook("stop", dict(self.ev("Stop"), session_id="s9"),
                                    env_extra={"COOK_HOOK_STOP_ALWAYS": "1"})[1]["systemMessage"]
                self.assertEqual(msg, cook_hook.WRONG_REPO_NOTE)
                self.assertFalse((self.proj_dir / "go.ran").exists())

    def test_wrong_repo_note_rides_along_with_findings(self):
        lock = self._mixed(repo_id="git:0000000000000000")
        lock["parts"][0]["commands"]["typecheck"] = "echo 'src/a.tsx(1,1): error TS1: e'; exit 2"
        (self.proj_dir / ".cook" / "stack.lock.json").write_text(json.dumps(lock))
        msg = self.run_hook("stop", self.ev("Stop"), env_extra={"COOK_HOOK_STOP_ALWAYS": "1"})[1]["systemMessage"]
        lines = msg.splitlines()
        self.assertEqual(lines[0], "cook: frontend:typecheck 1 error (total 1 error)")
        self.assertEqual(lines[-1], cook_hook.WRONG_REPO_NOTE)

    def test_v17_lock_never_runs_git(self):
        Proj(self.proj_dir, {"lintFile": "true", "typecheck": "exit 1"})
        real = cook_hook.repo_ids
        cook_hook.repo_ids = lambda r: self.fail("repo_ids called for a lock without custom parts")
        try:
            self.assertTrue(cook_hook.custom_allowed(self.proj_dir, {"parts": []}, {"root": "."}, "s"))
        finally:
            cook_hook.repo_ids = real
        self._dirty()
        self.run_hook("stop", self.ev("Stop"))
        st = json.loads(next(self.state.glob("*.json")).read_text())
        self.assertNotIn("repoId", st)
        self.assertNotIn("repoIds", st)

    # ---- v1.8.0 fix round 1: repo identity with both ids (same_repo)
    def _commit(self, d: Path, msg: str):
        self._git(d, "commit", "-q", "--allow-empty", "-m", msg)

    def test_repo_ids_shape(self):
        plain = self.tmp / "plain"
        plain.mkdir()
        ids = cook_hook.repo_ids(plain)
        self.assertIsNone(ids["git"])
        self.assertRegex(ids["path"], r"^path:[0-9a-f]{16}$")
        self.assertFalse(ids["shallow"])
        self.assertEqual(cook_hook.repo_id(plain), ids["path"])
        a = self.tmp / "a"
        a.mkdir()
        self._git(a, "init", "-q")
        self._commit(a, "root")
        ids = cook_hook.repo_ids(a)
        self.assertRegex(ids["git"], r"^git:[0-9a-f]{16}$")
        self.assertEqual(cook_hook.repo_id(a), ids["git"])
        self.assertFalse(ids["shallow"])

    def test_same_repo_setup_before_first_commit(self):
        a = self.tmp / "a"
        a.mkdir()
        self._git(a, "init", "-q")
        ids = cook_hook.repo_ids(a)
        self.assertIsNone(ids["git"])
        stored = {"git": ids["git"], "path": ids["path"]}
        self.assertTrue(cook_hook.same_repo(stored, a))
        self._commit(a, "first")
        self.assertIsNotNone(cook_hook.repo_ids(a)["git"])
        self.assertTrue(cook_hook.same_repo(stored, a))  # matched by path after the first commit
        self.assertTrue(cook_hook.same_repo(ids["path"], a))  # legacy string of the path id too
        # a clone elsewhere cannot be matched until update fills in the git id
        subprocess.run(["git", "clone", "-q", str(a), str(self.tmp / "c")], check=True, capture_output=True)
        self.assertFalse(cook_hook.same_repo(stored, self.tmp / "c"))
        self.assertTrue(cook_hook.same_repo(dict(stored, git=cook_hook.repo_id(a)), self.tmp / "c"))

    def test_same_repo_shallow_clone(self):
        a = self.tmp / "a"
        a.mkdir()
        self._git(a, "init", "-q")
        for m in ("one", "two", "three"):
            self._commit(a, m)
        full = cook_hook.repo_ids(a)
        sh = self.tmp / "shallow"
        subprocess.run(["git", "clone", "-q", "--depth", "1", "file://" + str(a), str(sh)],
                       check=True, capture_output=True)
        ids = cook_hook.repo_ids(sh)
        self.assertTrue(ids["shallow"])
        self.assertNotEqual(ids["git"], full["git"])  # the shallow root is not the real root
        self.assertTrue(cook_hook.same_repo({"git": full["git"], "path": full["path"]}, sh))
        self.assertTrue(cook_hook.same_repo(full["git"], sh))
        self.assertFalse(cook_hook.same_repo(None, sh))  # missing id still fails safe
        self.assertFalse(cook_hook.same_repo({"git": None, "path": None}, sh))

    def test_same_repo_legacy_string(self):
        a = self.tmp / "a"
        a.mkdir()
        self._git(a, "init", "-q")
        self._commit(a, "root")
        ids = cook_hook.repo_ids(a)
        self.assertTrue(cook_hook.same_repo(ids["git"], a))
        self.assertTrue(cook_hook.same_repo(ids["path"], a))
        self.assertTrue(cook_hook.same_repo(cook_hook.repo_id(a), a))
        self.assertFalse(cook_hook.same_repo("git:0000000000000000", a))

    def test_same_repo_different_repo(self):
        a, b = self.tmp / "a", self.tmp / "b"
        for d, m in ((a, "a"), (b, "b")):
            d.mkdir()
            self._git(d, "init", "-q")
            self._commit(d, m)
        ia = cook_hook.repo_ids(a)
        self.assertFalse(cook_hook.same_repo({"git": ia["git"], "path": ia["path"]}, b))
        self.assertFalse(cook_hook.same_repo(ia["git"], b))
        self.assertFalse(cook_hook.same_repo({"git": ia["git"], "path": None}, b))
        plain = self.tmp / "plain"
        plain.mkdir()
        self.assertFalse(cook_hook.same_repo({"git": None, "path": cook_hook.repo_ids(plain)["path"]}, a))

    def test_same_repo_missing_id(self):
        a = self.tmp / "a"
        a.mkdir()
        self._git(a, "init", "-q")
        self._commit(a, "root")
        for stored in (None, "", {}, {"git": None, "path": None}, {"git": "", "path": ""}, 42, []):
            with self.subTest(stored=stored):
                self.assertFalse(cook_hook.same_repo(stored, a))

    def test_custom_part_uses_repo_ids(self):
        ids = cook_hook.repo_ids(self.proj_dir)  # no git here: path id only
        both = {"git": ids["git"], "path": ids["path"]}
        cases = [  # (lock repoIds, lock repoId, part repoIds, allowed)
            (both, None, None, True),
            (None, None, both, True),
            (both, "git:0000000000000000", None, True),        # repoIds wins over legacy repoId
            ({"git": "git:0000000000000000", "path": "path:0000000000000000"}, None, None, False),
            (both, None, {"git": "git:1111111111111111", "path": None}, False),  # every stored id must match
            ({"git": None, "path": None}, None, None, False),  # empty -> missing -> fail safe
        ]
        for lock_ids, lock_id, part_ids, ok in cases:
            with self.subTest(lock=lock_ids, legacy=lock_id, part=part_ids):
                for f in self.state.glob("*.json") if self.state.is_dir() else []:
                    f.unlink()
                (self.proj_dir / "go.ran").unlink(missing_ok=True)
                lock = self._mixed(repo_id=lock_id)
                if lock_ids is not None:
                    lock["repoIds"] = lock_ids
                if part_ids is not None:
                    lock["parts"][1]["repoIds"] = part_ids
                (self.proj_dir / ".cook" / "stack.lock.json").write_text(json.dumps(lock))
                out = self.run_hook("post-edit", self.ev("PostToolUse", "backend/main.go"))[1]
                if ok:
                    self.assertEqual(out["decision"], "block")
                    self.assertTrue((self.proj_dir / "go.ran").exists())
                else:
                    self.assertEqual(out["hookSpecificOutput"]["additionalContext"], cook_hook.WRONG_REPO_NOTE)
                    self.assertFalse((self.proj_dir / "go.ran").exists())

    # ---- v1.8.0 fix round 1: B3, runner noise is not counted as errors (custom parts)
    MAKE_GOFMT = "greet/shout.go\nmake: *** [lint] Error 1\n"
    NOISE = ("> app@1.0.0 lint\n> node check.js\n\nmake[1]: Entering directory '/p/backend'\n"
             "Something real went wrong in check.js\nexit status 1\nFAIL\tex.com/m\t0.1s\n"
             "npm ERR! code ELIFECYCLE\nnpm error code 1\nmake[1]: Leaving directory '/p/backend'\n"
             "make: *** [lint] Error 1\n")

    def test_failure_summary(self):
        fs = cook_hook.failure_summary
        self.assertEqual(fs(self.MAKE_GOFMT, "make lint", 2), "`make lint` exited 2: listed greet/shout.go")
        self.assertEqual(fs(self.NOISE, "make lint", 2), "Something real went wrong in check.js")
        self.assertEqual(fs("exit status 1\nFAIL\nmake: *** [lint] Error 1\n", "make lint", 2), "`make lint` exited 2")
        self.assertEqual(fs("a.go\nb.go\nc.go\nd.go\ne.go\n", "make fmt", 1),
                         "`make fmt` exited 1: listed a.go, b.go, c.go (+2 more)")

    def test_stop_custom_part_counts_noise_as_one_error(self):
        (self.proj_dir / "backend").mkdir(parents=True)
        (self.proj_dir / "backend" / "make.txt").write_text(self.MAKE_GOFMT)
        (self.proj_dir / "backend" / "noise.txt").write_text(self.NOISE)
        self._mixed(backend_cmds={"lintFile": "true", "lint": "cat make.txt; exit 2",
                                  "typecheck": "cat noise.txt; exit 2"})
        msg = self.run_hook("stop", self.ev("Stop"), env_extra={"COOK_HOOK_STOP_ALWAYS": "1"})[1]["systemMessage"]
        lines = msg.splitlines()
        self.assertEqual(lines[0], "cook: backend:typecheck 1 error; backend:lint 1 error (total 2 errors)")
        self.assertIn("Something real went wrong in check.js", lines)
        self.assertIn("`cat make.txt; exit 2` exited 2: listed greet/shout.go", lines)
        for noise in ("make: ***", "Leaving directory", "exit status", "npm ERR!", "> app@", "FAIL"):
            self.assertNotIn(noise, msg)

    def test_post_custom_part_noise_and_real_diags(self):
        (self.proj_dir / "backend").mkdir(parents=True)
        (self.proj_dir / "backend" / "noise.txt").write_text(self.NOISE)
        self._mixed(backend_cmds={"lintFile": "cat noise.txt; exit 2"})
        r = self.run_hook("post-edit", self.ev("PostToolUse", "backend/main.go"))[1]["reason"]
        self.assertEqual(r.splitlines(), ["cook: main.go — lintFile 1 error", "Something real went wrong in check.js"])
        # parsed findings stay findings; the make tally next to them is not one
        (self.proj_dir / "backend" / "vet.txt").write_text(
            "# ex.com/m\nvet: ./main.go:2:3: undefined: x\nmake: *** [lint] Error 1\n")
        self._mixed(backend_cmds={"lintFile": "cat vet.txt; exit 2"})
        r = self.run_hook("post-edit", self.ev("PostToolUse", "backend/main.go"))[1]["reason"]
        self.assertEqual(r.splitlines(), ["cook: main.go — lintFile 1 error", "./main.go:2:3 error undefined: x"])
        # "Would reformat: X" stays a diagnostic
        (self.proj_dir / "backend" / "fmt.txt").write_text("Would reformat: main.go\nmake: *** [fmt] Error 1\n")
        self._mixed(backend_cmds={"lintFile": "cat fmt.txt; exit 2"})
        r = self.run_hook("post-edit", self.ev("PostToolUse", "backend/main.go"))[1]["reason"]
        self.assertIn("main.go: not formatted (run the formatter)", r)

    def test_cook_part_fallback_unchanged(self):
        """v1.7.0: a cook part's unparsed failure still shows every meaningful line."""
        res = cook_hook.run_command("lint", "printf 'a.ts\\nmake: *** [x] Error 1\\n'; exit 2",
                                    self.tmp, dict(os.environ), 10)
        self.assertEqual(res.diags, [("error", "a.ts"), ("error", "make: *** [x] Error 1")])


    # ---- v1.9.0: mobile diagnostics (real dart / swift / swiftlint / swift-format output)
    def _run_fixture(self, text: str, cmd_tail: str = "exit 1", name="lint") -> cook_hook.Result:
        (self.tmp / "out.txt").write_text(text.replace("{ROOT}", str(self.tmp)))
        return cook_hook.run_command(name, f"cat out.txt; {cmd_tail}", self.tmp, dict(os.environ), 10)

    def test_parse_dart_analyze_real(self):
        res = self._run_fixture(DART_ALL_OUT, "exit 3")
        self.assertTrue(res.failed)
        self.assertEqual(res.diags, [
            ("error", "lib/a.dart:3:11 error A value of type 'String' can't be assigned to a variable of type 'int'. "
                      "Try changing the type of the variable, or casting the right-hand type to 'int'. "
                      "(invalid_assignment)"),
            ("error", "lib/a.dart:5:10 error The function 'undefinedFn' isn't defined. Try importing the library "
                      "that defines 'undefinedFn', correcting the name to the name of an existing function, or "
                      "defining a function named 'undefinedFn'. (undefined_function)"),
            ("warning", "lib/a.dart:3:7 warning The value of the local variable 'x' isn't used. Try removing the "
                        "variable or using it. (unused_local_variable)"),
            ("warning", "lib/a.dart:4:7 warning The value of the local variable 'unused' isn't used. Try removing "
                        "the variable or using it. (unused_local_variable)"),
            ("warning", "lib/b.dart:2:3 warning Use 'const' for final variables initialized to a constant value. "
                        "Try replacing 'final' with 'const'. (prefer_const_declarations)")])
        self.assertEqual(cook_hook.diag_key(res.diags[0][1]), ("lib/a.dart", "3", "11", "invalid_assignment"))

    def test_post_dart_file_path_is_part_relative(self):
        """`dart analyze lib/a.dart` names the file `a.dart`: the hook puts `lib/` back."""
        (self.proj_dir / "dart.txt").write_text(DART_FILE_OUT)
        Proj(self.proj_dir, {"lintFile": "cat dart.txt; exit 3"}, globs=("**/*.dart",), protected=())
        (self.proj_dir / "lib").mkdir()
        (self.proj_dir / "lib" / "a.dart").write_text("x")
        r = self.run_hook("post-edit", self.ev("PostToolUse", "lib/a.dart"))[1]["reason"].splitlines()
        self.assertEqual(r[0], "cook: lib/a.dart — lintFile 2 errors, 2 warnings")
        self.assertTrue(r[1].startswith("lib/a.dart:3:11 error A value of type 'String'"), r[1])
        self.assertTrue(r[3].startswith("lib/a.dart:3:7 warning The value of the local variable 'x'"), r[3])
        self.assertNotIn("Analyzing", "\n".join(r))
        self.assertEqual(cook_hook.relocate([("error", "b.dart:1:1 error x"), ("error", "other.dart:1:1 error y")],
                                            "lib/b.dart"),
                         [("error", "lib/b.dart:1:1 error x"), ("error", "other.dart:1:1 error y")])

    def test_parse_dart_format_real(self):
        res = self._run_fixture(DART_FMT_OUT)
        self.assertEqual(res.diags, [("error", "lib/a.dart: not formatted (run the formatter)")])

    def test_parse_swift_build_real(self):
        res = self._run_fixture(SWIFT_BUILD_OUT)
        self.assertTrue(res.failed)
        self.assertEqual(res.diags, [
            ("error", "Sources/App/main.swift:1:14 error cannot convert value of type 'String' to specified type 'Int'"),
            ("error", "Sources/App/main.swift:6:1 error cannot find 'undefinedFn' in scope"),
            ("warning", "Sources/App/main.swift:4:9 warning initialization of immutable value 'y' was never used; "
                        "consider replacing with assignment to '_' or removing it [#no-usage]")])

    def test_parse_swiftlint_real(self):
        res = self._run_fixture(SWIFTLINT_OUT, "exit 2")
        self.assertEqual([s for s, _ in res.diags], ["warning", "error", "error", "warning"])
        self.assertEqual(res.diags[1], ("error", "Sources/App/Lint.swift:3:9 error Identifier Name Violation: "
                                                 "Variable name 'a' should be between 3 and 40 characters long "
                                                 "(identifier_name)"))
        self.assertEqual(cook_hook.diag_key(res.diags[0][1]), ("Sources/App/Lint.swift", "4", "33", "force_unwrapping"))
        self.assertNotIn("Linting", " ".join(t for _, t in res.diags))

    def test_parse_swift_format_lint_real(self):
        res = self._run_fixture(SWIFT_FORMAT_OUT, "exit 0")  # swift format lint exits 0 without --strict
        self.assertFalse(res.failed)
        self.assertEqual(len(res.diags), 5)
        self.assertEqual(res.diags[3], ("warning", "Sources/App/Lint.swift:5:8 warning [Spacing] remove 1 space"))

    def test_parse_flutter_gradle_kotlin_documented(self):
        d, _ = cook_hook.parse(FLUTTER_OUT)
        self.assertEqual(d, [
            ("error", "lib/main.dart:5:10 error The function 'undefinedFn' isn't defined (undefined_function)"),
            ("warning", "lib/main.dart:1:8 warning Unused import: 'dart:io' (unused_import)"),
            ("warning", "lib/main.dart:9:12 warning Use 'const' with the constructor to improve performance "
                        "(prefer_const_constructors)")])
        d, _ = cook_hook.parse(GRADLE_LINT_OUT)
        self.assertEqual(d, [
            ("error", "app/src/main/java/com/ex/MainActivity.kt:12 error Missing permissions required by "
                      "LocationManager.getLastKnownLocation (MissingPermission)"),
            ("warning", "app/src/main/res/layout/main.xml:7 warning Hardcoded string \"Hello\", should use "
                        "@string resource (HardcodedText)")])
        self.assertEqual(cook_hook.diag_key(d[0][1])[3], "MissingPermission")
        d, _ = cook_hook.parse(KOTLIN_OUT)
        self.assertEqual(d, [
            ("error", "/p/app/src/main/java/com/ex/Main.kt:12:5 error Unresolved reference 'foo'."),
            ("warning", "/p/app/src/main/java/com/ex/Main.kt:3:9 warning Variable 'x' is never used"),
            ("error", "/p/app/src/Old.kt:4:2 error Type mismatch: inferred type is String but Int was expected")])
        # Gradle's own failure footer is runner noise for a custom part
        self.assertEqual(cook_hook.failure_summary(GRADLE_NOISE, "./gradlew lint", 1),
                         "Execution failed for task ':app:lint'.")

    # ---- v1.25.0: Kotlin
    def kotlin(self, commands, off=()):
        Proj(self.proj_dir, {}, parts=[{"root": ".", "stack": "kotlin", "packageManager": "gradle", "off": list(off),
                                        "protectedFiles": ["gradle/wrapper/**", "**/*baseline*.xml"],
                                        "fileGlobs": ["**/*.kt", "**/*.kts"], "commands": commands}])

    def gradlew(self, body):
        f = self.proj_dir / "gradlew"
        f.write_text(f"#!/bin/sh\necho \"$*\" >> ran\n{body}\n")
        f.chmod(0o755)

    def kotlin_stop(self):
        out = self.run_hook("stop", self.ev("Stop"), env_extra={"COOK_HOOK_STOP_ALWAYS": "1"})[1]
        return out["systemMessage"] if out else ""

    def test_kotlin_checks_share_one_gradle_run(self):
        self.kotlin({"typecheck": "./gradlew testClasses --continue", "lint": "./gradlew ktlintCheck detektMain --continue"})
        self.gradlew("exit 0")
        self.assertEqual(self.kotlin_stop(), "")
        self.assertEqual((self.proj_dir / "ran").read_text(), "testClasses ktlintCheck detektMain --continue\n")

    def test_android_lint_shows_every_problem_in_the_report(self):
        self.kotlin({"lint": "./gradlew lint --continue"})
        rep = self.proj_dir / "app/build/lint-results-debug.txt"
        rep.parent.mkdir(parents=True)
        one = f"{self.proj_dir}/app/A.kt:3: Error: Missing super call [MissingSuperCall]"
        rep.write_text(f"{one}\n{self.proj_dir}/app/B.kt:9: Error: Needs API 28 [NewApi]\n2 errors\n")
        self.gradlew(f"echo 'Lint found 2 errors. First failure:'; echo '{one}'; echo 'The full lint text report is located at:'; "
                     f"echo '  {rep}'; exit 1")
        msg = self.kotlin_stop()
        self.assertIn("app/A.kt:3 error Missing super call (MissingSuperCall)", msg)
        self.assertIn("app/B.kt:9 error Needs API 28 (NewApi)", msg)
        self.assertIn("2 errors", msg)

    def test_a_gradle_run_that_checked_nothing_is_not_a_finding(self):
        self.kotlin({"typecheck": "./gradlew testClasses --continue"})
        for says, want in (("Unable to locate a Java Runtime.", "Java"),
                           ("ERROR: JAVA_HOME is set to an invalid directory: /nope", "Java"),
                           ("> SDK location not found. Define one", "the Android SDK"),
                           ("> Cannot find a Java installation on your machine matching: {languageVersion=17, x}", "Java 17"),
                           ("> Could not resolve all files for configuration x", "a library this build needs")):
            with self.subTest(want):
                self.gradlew(f"echo '{says}'; exit 1")
                self.assertIn(f"typecheck skipped ({want} not installed)", self.kotlin_stop())
        self.gradlew("echo 'e: file:///p/A.kt:1:2 Bad type'; echo '> Could not resolve all files for x'; exit 1")
        self.assertIn("Bad type", self.kotlin_stop())

    def test_a_ktlint_crash_is_not_a_finding(self):
        self.kotlin({"lintFile": "ktlint {file}"})
        (self.proj_dir / "bin").mkdir()
        k = self.proj_dir / "bin" / "ktlint"
        k.write_text("#!/bin/sh\necho 'Exception in thread \"main\" java.lang.ExceptionInInitializerError'; exit 1\n")
        k.chmod(0o755)
        (self.proj_dir / "a.kt").write_text("")
        out = self.run_hook("post-edit", self.ev("PostToolUse", "a.kt"), env_extra={"PATH": f"{k.parent}:/usr/bin:/bin"})[1]
        self.assertNotIn("decision", out or {})

    def test_kotlin_silenced_checks_are_reported(self):
        self.kotlin({"floorFile": "true {file}"})
        for f in ("a.kt", "build.gradle.kts"):
            (self.proj_dir / f).write_text("")

        def post(old, new, file="a.kt"):
            e = self.ev("PostToolUse", file)
            e["tool_input"].update(old_string=old, new_string=new)
            out = self.run_hook("post-edit", e)[1]
            return out["reason"] if out else ""
        self.assertIn("whole file", post("x", '@file:Suppress("a")\nx'))
        self.assertIn("without a reason", post("x", '@SuppressLint("NewApi")\nx'))
        self.assertEqual(post("x", '@Suppress("a") // checked above\nx'), "")
        self.assertEqual(post("x", '// checked above\n@Suppress("a")\nx'), "")
        self.assertEqual(post('@Suppress("a") x', '@Suppress("a") y'), "")
        for loose in ("abortOnError = false", "ignoreFailures = true", 'disable += "NewApi"'):
            self.assertIn("ignore problems", post("x", loose, "build.gradle.kts"))
        self.assertEqual(post("x", 'implementation("a:b:1")', "build.gradle.kts"), "")

    # ---- v1.9.0: lock v2 per-part opt-outs (hook contract)
    def _v2(self, parts: list, **top) -> None:
        (self.proj_dir / ".cook").mkdir(exist_ok=True)
        lock = {"lockVersion": 2, "parts": parts, **top}
        (self.proj_dir / ".cook" / "stack.lock.json").write_text(json.dumps(lock))
        (self.proj_dir / "src").mkdir(exist_ok=True)
        (self.proj_dir / "src" / "a.ts").write_text("x\n")

    @staticmethod
    def _web(off=(), commands=None, **extra) -> dict:
        part = {"root": ".", "stack": "web", "source": "cook", "packageManager": "npm", "setupMode": "custom",
                "commands": commands if commands is not None else {"lintFile": "touch post.ran; true",
                                                                   "typecheck": "touch stop.ran; exit 1"},
                "protectedFiles": ["eslint.config.*", "tsconfig*.json", "vitest.config.*"],
                "fileGlobs": ["**/*.ts"], "off": list(off)}
        part.update(extra)
        return part

    def _deny(self, f: str) -> bool:
        out = self.run_hook("pre-edit", self.ev("PreToolUse", f))[1]
        return bool(out) and out["hookSpecificOutput"]["permissionDecision"] == "deny"

    def test_v2_no_off_same_as_v1(self):
        self._v2([self._web()])
        self.assertTrue(self._deny("eslint.config.js"))
        self.assertTrue(self._deny("tsconfig.json"))
        out = self.run_hook("post-edit", self.ev("PostToolUse", "src/a.ts"))
        self.assertEqual(out, (0, None, ""))
        self.assertTrue((self.proj_dir / "post.ran").exists())
        self.assertIn("typecheck", self.run_hook("stop", self.ev("Stop"))[1]["systemMessage"])

    def test_v2_hook_pre_off_keeps_cook_dir_protection(self):
        self._v2([self._web(off=["hook.pre"])])
        for f in ("eslint.config.js", "tsconfig.json", "vitest.config.ts", "src/a.ts"):
            self.assertFalse(self._deny(f), f)
        for f in (".cook/stack.lock.json", ".cook/web/floor/rules/no-eval.yml", ".cook/web/base/tsconfig.json"):
            self.assertTrue(self._deny(f), f)

    def test_v2_guard_configs_off(self):
        # with the lock's own list: only those globs are let go
        self._v2([self._web(off=["guard.configs"], guardFiles=["eslint.config.*"])])
        self.assertFalse(self._deny("eslint.config.js"))
        self.assertTrue(self._deny("tsconfig.json"))
        self.assertTrue(self._deny(".cook/web/base/eslint.config.js"))
        # without it: known lint/type config names are let go, other protected files stay
        self._v2([self._web(off=["guard.configs"])])
        self.assertFalse(self._deny("eslint.config.js"))
        self.assertFalse(self._deny("tsconfig.app.json"))
        self.assertTrue(self._deny("vitest.config.ts"))
        # v1.9.1: the user's own file is let go even when a wider stack glob covers it
        self._v2([self._web(off=["guard.configs"], guardFiles=["tsconfig.json"])])
        self.assertFalse(self._deny("tsconfig.json"))
        self.assertTrue(self._deny("tsconfig.app.json"))
        self.assertTrue(self._deny("eslint.config.js"))
        self._v2([self._web(guardFiles=["tsconfig.json"])])        # guard on: still denied
        self.assertTrue(self._deny("tsconfig.json"))
        self.assertEqual(cook_hook.guarded_patterns({"protectedFiles": ["a", "b"], "off": ["hook.pre"]}), [])
        self.assertEqual(cook_hook.guarded_patterns({"protectedFiles": ["a", 3], "off": "hook.pre"}), ["a"])

    def test_v2_hook_post_off(self):
        self._v2([self._web(off=["hook.post"])])
        self.assertEqual(self.run_hook("post-edit", self.ev("PostToolUse", "src/a.ts")), (0, None, ""))
        self.assertFalse((self.proj_dir / "post.ran").exists())
        # the part is still marked, so the end-of-turn check runs
        self.assertIn("typecheck", self.run_hook("stop", self.ev("Stop"))[1]["systemMessage"])
        self.assertTrue((self.proj_dir / "stop.ran").exists())

    def test_v2_hook_stop_off(self):
        self._v2([self._web(off=["hook.stop"])])
        self.run_hook("post-edit", self.ev("PostToolUse", "src/a.ts"))
        self.assertTrue((self.proj_dir / "post.ran").exists())
        self.assertEqual(self.run_hook("stop", self.ev("Stop")), (0, None, ""))
        self.assertEqual(self.run_hook("stop", self.ev("Stop"), env_extra={"COOK_HOOK_STOP_ALWAYS": "1"}),
                         (0, None, ""))
        self.assertFalse((self.proj_dir / "stop.ran").exists())
        # both off: the part is never marked and nothing runs
        (self.proj_dir / "post.ran").unlink()
        self._v2([self._web(off=["hook.post", "hook.stop"])])
        self.assertEqual(self.run_hook("post-edit", self.ev("PostToolUse", "src/a.ts")), (0, None, ""))
        self.assertFalse((self.proj_dir / "post.ran").exists())
        st = json.loads(next(self.state.glob("*.json")).read_text())
        self.assertEqual(st.get("dirty"), [])

    def test_v2_off_is_per_part(self):
        api = {"root": "api", "stack": "python", "source": "cook", "packageManager": "uv",
               "commands": {"typecheck": "touch ../api.ran; echo 'a.py:1:1: error boom'; exit 1"},
               "protectedFiles": ["pyproject.toml"], "fileGlobs": ["**/*.py"], "off": ["hook.stop", "hook.pre"]}
        web = self._web(commands={"typecheck": "touch web.ran; exit 1"})
        self._v2([web, api])
        (self.proj_dir / "api").mkdir()
        self.assertFalse(self._deny("api/pyproject.toml"))
        self.assertTrue(self._deny("tsconfig.json"))
        self.assertTrue(self._deny("api/.cook/python/floor/rules/x.yml"))
        msg = self.run_hook("stop", self.ev("Stop"), env_extra={"COOK_HOOK_STOP_ALWAYS": "1"})[1]["systemMessage"]
        self.assertTrue(msg.startswith("cook: .:typecheck 1 error"), msg)
        self.assertNotIn("api:", msg)
        self.assertFalse((self.proj_dir / "api.ran").exists())

    def test_needed_events(self):
        ne = cook_hook.needed_events
        self.assertEqual(ne([{"root": "."}]), ["PreToolUse", "PostToolUse", "Stop"])  # v1 part
        self.assertEqual(ne([{"off": ["hook.pre", "hook.post", "hook.stop"]}]), ["PreToolUse"])
        self.assertEqual(ne([{"off": ["hook.post"]}]), ["PreToolUse", "PostToolUse", "Stop"])
        self.assertEqual(ne([{"off": ["hook.stop"]}]), ["PreToolUse", "PostToolUse"])
        self.assertEqual(ne([{"off": ["hook.post", "hook.stop"]}, {"off": ["hook.stop"]}]),
                         ["PreToolUse", "PostToolUse"])
        self.assertEqual(ne([]), ["PreToolUse"])

    def test_format_slot_runs_at_stop_only(self):
        (self.proj_dir / "fmt.txt").write_text("Would reformat: src/a.py\n1 file would be reformatted\n")
        self._v2([self._web(commands={"lintFile": "true", "format": "touch fmt.ran; cat fmt.txt; exit 1"})])
        self.run_hook("post-edit", self.ev("PostToolUse", "src/a.ts"))
        self.assertFalse((self.proj_dir / "fmt.ran").exists())  # never per edit
        msg = self.run_hook("stop", self.ev("Stop"))[1]["systemMessage"].splitlines()
        self.assertEqual(msg, ["cook: format 1 error (total 1 error)", "src/a.py: not formatted (run the formatter)"])
        self.assertEqual((self.proj_dir / "src" / "a.ts").read_text(), "x\n")  # checked, never fixed

    def test_origin_yours_gets_custom_noise_handling(self):
        """L3: a `yours:*` / `other` command in a cook (hybrid) part drops runner noise."""
        (self.proj_dir / "noise.txt").write_text(self.NOISE)
        cmds = {"lintFile": "cat noise.txt; exit 2", "lint": "cat noise.txt; exit 2",
                "typecheck": "cat noise.txt; exit 2"}
        self._v2([self._web(commands=cmds, origin={"lint": "yours", "typecheck": "cook"})])
        r = self.run_hook("post-edit", self.ev("PostToolUse", "src/a.ts"))[1]["reason"]
        self.assertEqual(r.splitlines(), ["cook: src/a.ts — lintFile 1 error", "Something real went wrong in check.js"])
        msg = self.run_hook("stop", self.ev("Stop"))[1]["systemMessage"]
        head = msg.splitlines()[0]
        self.assertIn("lint 1 error", head)
        self.assertNotIn("typecheck 1 error", head)  # cook's own command keeps the v1.7.0 raw-lines fallback
        self.assertIn("make: *** [lint] Error 1", msg)
        # origin inside `commands`, and `other`
        p = {"commands": {"lint": "x", "origin": {"lint": "other"}}}
        self.assertTrue(cook_hook.noisy(p, "lint") and cook_hook.noisy(p, "lintFile"))
        self.assertFalse(cook_hook.noisy(p, "typecheck"))
        self.assertFalse(cook_hook.noisy({"commands": {}}, "lint"))
        self.assertTrue(cook_hook.noisy({"source": "custom"}, "typecheck"))
        self.assertTrue(cook_hook.noisy({"origin": {"types": "yours"}}, "typecheck"))


if __name__ == "__main__":
    unittest.main(verbosity=1)
