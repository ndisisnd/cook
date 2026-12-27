#!/usr/bin/env python3
"""Tests for scripts/cook_detect.py (v1.8.0 + v1.9.0). Dev tool, stdlib only.

    python3 tests/test_cook_detect.py

Every fixture is built in a temp folder inside the test. Tools are faked with
small shell scripts on PATH, except the Go tests, which use a real Go toolchain
(env COOK_GO_BIN = the go binary or its bin folder, else `go` on PATH; skipped
when neither exists). The npm test needs `npm` on PATH. No network.

v1.9.0 real-tool proofs (M4), each skipped when its tool is missing: Dart
package (`dart`), SwiftPM package (`swift`, `swift format`, `swiftlint`),
Xcode app layout + SwiftLint (`swiftlint`; the .xcodeproj is a stub folder,
xcodebuild is never run), floor evidence (env COOK_AST_GREP_BIN or `ast-grep`
on PATH). Flutter, Gradle and React Native tools are faked (no install).
"""
from __future__ import annotations

import json
import os
import shutil
import stat
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

COOK_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(COOK_ROOT / "scripts"))
import check_stacks as cs  # noqa: E402
import cook_detect as cd  # noqa: E402

SCHEMA = json.loads(cs.SCHEMA.read_text(encoding="utf-8"))
REPO_ID = "git:0123456789abcdef"


def go_bin() -> str | None:
    env = os.environ.get("COOK_GO_BIN")
    if env:
        p = Path(env)
        p = p / "go" if p.is_dir() else p
        return str(p.parent) if p.is_file() else None
    found = shutil.which("go")
    return str(Path(found).parent) if found else None


def write(root: Path, rel: str, text: str = "") -> Path:
    p = root / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text)
    return p


def tool(bindir: Path, name: str, body: str) -> None:
    p = write(bindir, name, "#!/bin/sh\n" + body + "\n")
    p.chmod(p.stat().st_mode | stat.S_IXUSR)


def pkg(root: Path, rel: str, data: dict) -> None:
    write(root, rel, json.dumps(data))


class Base(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.tmp = Path(self._tmp.name).resolve()
        self.repo = self.tmp / "repo"
        self.repo.mkdir()
        self.bin = self.tmp / "bin"
        self.bin.mkdir()
        env = {"PATH": f"{self.bin}{os.pathsep}{os.environ.get('PATH', '')}"}
        self._env = mock.patch.dict(os.environ, env)
        self._env.start()

    def tearDown(self):
        self._env.stop()
        self._tmp.cleanup()

    def assertValidCustom(self, final: dict) -> None:
        # setup writes only the stack-file keys (cook_stack.CUSTOM_FILE_KEYS); leftovers and
        # offered (Xcode's OFF-by-default xcodebuild) are reports for setup to show.
        self.assertIsInstance(final.get("leftovers"), list)
        doc = {k: v for k, v in final.items() if k not in ("leftovers", "offered")}
        doc["repoId"] = REPO_ID
        self.assertEqual(cs.validate(doc, SCHEMA, SCHEMA), [])
        self.assertEqual(cs.custom_checks(doc, self.tmp / "x" / "stack.json"), [])


# ---------------------------------------------------------------- find_parts


class FindParts(Base):
    def roots(self):
        return [p["root"] for p in cd.find_parts(self.repo)]

    def test_react_plus_go(self):
        pkg(self.repo, "frontend/package.json", {"dependencies": {"react": "19"}})
        write(self.repo, "backend/go.mod", "module x\n\ngo 1.22\n")
        write(self.repo, "docs/readme.md")
        parts = cd.find_parts(self.repo)
        self.assertEqual(parts, [
            {"root": "backend", "markers": ["go.mod"], "workspaceRoot": False, "kind": "go"},
            {"root": "frontend", "markers": ["package.json"], "workspaceRoot": False, "kind": "web"},
        ])

    def test_empty_repo_is_one_root_part(self):
        write(self.repo, "main.py", "print(1)\n")
        self.assertEqual(cd.find_parts(self.repo), [{"root": ".", "markers": [], "workspaceRoot": False,
                                                     "kind": "unknown"}])

    def test_single_root_part(self):
        pkg(self.repo, "package.json", {"name": "a"})
        write(self.repo, "src/index.ts")
        self.assertEqual(self.roots(), ["."])

    def test_root_kept_beside_subparts_when_not_a_workspace(self):
        pkg(self.repo, "package.json", {"name": "tools"})
        write(self.repo, "api/go.mod", "module a\n")
        self.assertEqual(self.roots(), [".", "api"])

    def test_workspace_root_dropped_when_members_exist(self):
        pkg(self.repo, "package.json", {"workspaces": ["packages/*"]})
        pkg(self.repo, "packages/ui/package.json", {"name": "ui"})
        pkg(self.repo, "apps/web/package.json", {"name": "web"})
        write(self.repo, "services/api/go.mod", "module a\n")
        self.assertEqual(self.roots(), ["apps/web", "packages/ui", "services/api"])

    def test_other_workspace_markers(self):
        for marker in ("pnpm-workspace.yaml", "go.work"):
            with self.subTest(marker):
                shutil.rmtree(self.repo)
                self.repo.mkdir()
                pkg(self.repo, "package.json", {"name": "root"})
                write(self.repo, "go.mod", "module r\n")
                write(self.repo, marker, "")
                write(self.repo, "services/a/go.mod", "module a\n")
                self.assertEqual(self.roots(), ["services/a"])

    def test_workspace_root_without_members_stays(self):
        pkg(self.repo, "package.json", {"workspaces": ["libs/*"]})
        pkg(self.repo, "libs/a/package.json", {"name": "a"})  # libs/* is not scanned (F3)
        parts = cd.find_parts(self.repo)
        self.assertEqual([(p["root"], p["workspaceRoot"]) for p in parts], [(".", True)])

    def test_skips_hidden_vendor_and_deep_folders(self):
        for rel in ("node_modules/x/package.json", ".hidden/package.json", "vendor/package.json",
                    "dist/package.json", "build/package.json", ".cook/package.json",
                    "frontend/sub/package.json", "apps/.secret/package.json"):
            pkg(self.repo, rel, {})
        write(self.repo, "svc/pyproject.toml", "")
        parts = cd.find_parts(self.repo)
        self.assertEqual(parts, [{"root": "svc", "markers": ["pyproject.toml"], "workspaceRoot": False,
                                  "kind": "python"}])

    def test_requirements_and_setup_py_only_count_at_root(self):
        # R1: a docs/requirements.txt (docs build) or tools/setup.py is not a separate project.
        write(self.repo, "pyproject.toml", "[project]\nname='r'\n")
        write(self.repo, "docs/requirements.txt", "sphinx\n")
        write(self.repo, "tools/setup.py", "")
        write(self.repo, "apps/x/requirements-dev.txt", "ruff\n")
        self.assertEqual(cd.find_parts(self.repo), [{"root": ".", "markers": ["pyproject.toml"],
                                                     "workspaceRoot": False, "kind": "python"}])

    def test_requirements_at_root_is_a_marker(self):
        write(self.repo, "requirements.txt", "flask\n")
        write(self.repo, "setup.py", "")
        write(self.repo, "web/package.json", "{}")
        self.assertEqual(cd.find_parts(self.repo), [
            {"root": ".", "markers": ["requirements.txt", "setup.py"], "workspaceRoot": False, "kind": "python"},
            {"root": "web", "markers": ["package.json"], "workspaceRoot": False, "kind": "node"}])

    def test_deterministic_sorted(self):
        for name in ("zeta", "alpha", "mid"):
            write(self.repo, f"{name}/Cargo.toml", "[package]\nname='x'\n")
        write(self.repo, "pyproject.toml", "[project]\nname='r'\n")
        self.assertEqual(self.roots(), [".", "alpha", "mid", "zeta"])
        self.assertEqual(cd.find_parts(self.repo), cd.find_parts(self.repo))


# ---------------------------------------------------------------- detect


class Detect(Base):
    def test_go_with_makefile_runners_first(self):
        write(self.repo, "go.mod", "module x\n\ngo 1.22\n")
        write(self.repo, ".golangci.yml", "linters: {}\n")
        write(self.repo, "Makefile", "X := 1\n.PHONY: lint vet\nlint test: deps\n\tgolangci-lint run\n"
                                     "vet:\n\tgo vet ./...\ndeps:\n\ttrue\n")
        m = cd.detect(self.repo, ".")
        c = m["candidates"]
        self.assertEqual(c["typecheck"], ["make vet", cd.GO_BUILD])
        self.assertEqual(c["lint"][:3], ["make lint", "golangci-lint run", "go vet ./..."])
        self.assertEqual(c["test"], ["make test", "go test ./..."])
        self.assertEqual(len(c["lintFile"]), 1)
        self.assertIn("{file}", c["lintFile"][0])
        self.assertEqual(m["language"], "go")
        self.assertEqual(m["fileGlobs"], ["**/*.go"])
        self.assertEqual(m["protectedFiles"], [".golangci.yml"])
        self.assertEqual(m["detectedFrom"][:2], ["Makefile:vet", "Makefile:lint"])
        self.assertIn(".golangci.yml", m["detectedFrom"])
        self.assertEqual(m["commands"]["lint"], "make lint")
        self.assertEqual((m["name"], m["source"], m["version"], m["partRoot"]),
                         ("custom-root", "custom", "1", "."))

    def test_node_api_without_react(self):
        pkg(self.repo, "api/package.json", {
            "scripts": {"lint": "eslint .", "typecheck": "tsc --noEmit", "test": "vitest"},
            "devDependencies": {"eslint": "10", "typescript": "6"}})
        write(self.repo, "api/eslint.config.js", "export default []\n")
        write(self.repo, "api/tsconfig.json", "{}")
        write(self.repo, "api/pnpm-lock.yaml", "")
        m = cd.detect(self.repo, "api")
        c = m["candidates"]
        self.assertEqual(c["lint"], ["pnpm run lint", "eslint ."])
        self.assertEqual(c["typecheck"], ["pnpm run typecheck", "tsc --noEmit"])
        self.assertEqual(c["lintFile"], ["eslint {file}"])  # never a package script
        self.assertEqual(c["test"], ["pnpm run test"])
        self.assertEqual(m["language"], "typescript")
        self.assertEqual(m["name"], "custom-api")
        self.assertEqual(sorted(m["protectedFiles"]), ["eslint.config.js", "tsconfig.json"])

    def test_package_manager_from_repo_root_lockfile(self):
        write(self.repo, "pnpm-lock.yaml", "")
        pkg(self.repo, "packages/ui/package.json", {"scripts": {"lint": "x"}})
        self.assertEqual(cd.detect(self.repo, "packages/ui")["candidates"]["lint"], ["pnpm run lint"])
        self.assertEqual(cd.detect(self.repo, "packages/ui")["name"], "custom-packages-ui")

    def test_placeholder_test_script_ignored(self):
        pkg(self.repo, "package.json", {"scripts": {"test": 'echo "Error: no test specified" && exit 1'}})
        self.assertNotIn("test", cd.detect(self.repo, ".")["candidates"])

    def test_eslint_needs_a_config(self):
        pkg(self.repo, "package.json", {"devDependencies": {"eslint": "10"}})
        self.assertEqual(cd.detect(self.repo, ".")["candidates"], {})

    def test_rust(self):
        write(self.repo, "Cargo.toml", '[package]\nname = "x"\nedition = "2024"\n')
        write(self.repo, "rustfmt.toml", "")
        m = cd.detect(self.repo, ".")
        self.assertEqual(m["candidates"]["typecheck"], ["cargo check"])
        self.assertEqual(m["candidates"]["lint"], ["cargo clippy -- -D warnings", "cargo fmt --check"])
        self.assertEqual(m["candidates"]["lintFile"], [cd.RUSTFMT_FILE.replace("{edition}", "2024")])
        self.assertEqual(m["candidates"]["test"], ["cargo test"])
        self.assertEqual((m["language"], m["fileGlobs"]), ("rust", ["**/*.rs"]))

    def test_python_tool_sections(self):
        write(self.repo, "pyproject.toml", "[tool.ruff]\nline-length = 100\n[tool.mypy]\nstrict = true\n"
                                           "[tool.pytest.ini_options]\naddopts = '-q'\n")
        m = cd.detect(self.repo, ".")
        self.assertEqual(m["candidates"], {"typecheck": ["mypy ."], "lint": ["ruff check ."],
                                           "lintFile": ["ruff check {file}"], "test": ["pytest"]})
        self.assertEqual(m["language"], "python")

    def test_mypy_in_setup_cfg(self):
        write(self.repo, "pyproject.toml", "[project]\nname = 'a'\n")
        write(self.repo, "setup.cfg", "[metadata]\nname = a\n[mypy]\nstrict = True\n")
        self.assertEqual(cd.detect(self.repo, ".")["candidates"].get("typecheck"), ["mypy ."])
        write(self.repo, "setup.cfg", "[metadata]\nname = a\n")
        self.assertNotIn("typecheck", {k for k, v in cd.detect(self.repo, ".")["candidates"].items() if v})

    def test_taskfile(self):
        write(self.repo, "go.mod", "module x\n")
        write(self.repo, "Taskfile.yml", "version: '3'\nvars:\n  lint: x\ntasks:\n  lint:\n    cmds:\n"
                                         "      - go vet ./...\n  check-types:\n    cmds: [go build ./...]\n")
        c = cd.detect(self.repo, ".")["candidates"]
        self.assertEqual(c["lint"][0], "task lint")
        self.assertEqual(c["typecheck"][0], "task check-types")

    def test_empty_folder(self):
        m = cd.detect(self.repo, ".")
        self.assertEqual((m["candidates"], m["commands"], m["language"]), ({}, {}, "unknown"))

    def test_deterministic(self):
        write(self.repo, "go.mod", "module x\n")
        write(self.repo, "Makefile", "lint:\n\ttrue\n")
        self.assertEqual(cd.detect(self.repo, "."), cd.detect(self.repo, "."))


# ---------------------------------------------------------------- classify


def R(rc, out="", **kw):
    return cd.Run(rc, out, **kw)


class Classify(unittest.TestCase):
    """The key judgement: a broken command is dropped, a working command that
    found problems is kept."""

    FINDINGS = {
        "eslint stylish": (1, "/p/src/a.ts\n  3:7  error  'x' is unused  no-unused-vars\n\n✖ 1 problem\n"),
        "tsc errors exit 2": (2, "src/a.ts(3,7): error TS2322: Type 'string' is not assignable.\n"),
        "go build": (1, "# ex\n./main.go:6:6: declared and not used: x\n"),
        "go vet": (1, "# ex\nvet: ./main.go:7:2: fmt.Printf format %d reads arg #1, but call has 0 args\n"),
        "cargo exit 101": (101, "error[E0308]: mismatched types\n --> src/main.rs:2:18\n"),
        "make wrapping findings": (2, "golangci-lint run\nmain.go:3:1: exported func X (revive)\n"
                                      "make: *** [lint] Error 1\n"),
        "npm script findings": (1, "\n> x@1.0.0 lint\n> eslint .\n\n/p/a.js\n  1:1  error  bad  no-x\n"
                                   "npm error Lifecycle script `lint` failed with error:\nnpm error code 1\n"),
        "finding text says not found": (1, "src/a.ts:1:1 error Module './x' not found\n"),
        "mypy missing stub": (1, 'a.py:1: error: Cannot find implementation or library stub for module named "x"\n'),
        "pyright unresolved": (1, 'a.py:1:8 - error: Import "foo" could not be resolved\n'),
        "ruff": (1, "F821 Undefined name `x`\n --> a.py:1:1\n"),
        "gofmt check": (1, "Would reformat: main.go\n"),
    }
    BROKEN = {
        "exit 127": (127, "sh: definitely-not-a-tool: command not found\n", "definitely-not-a-tool"),
        "exit 127 dash style": (127, "sh: 1: golangci-lint: not found\n", "golangci-lint"),
        "exit 127 silent": (127, "", "command not found"),
        "exit 126": (126, "sh: ./lint.sh: Permission denied\n", "permission"),
        "make no target": (2, "make: *** No rule to make target 'lint'.  Stop.\n", "make has no target lint"),
        "npm missing script": (1, 'npm error Missing script: "lint"\n', "no script lint"),
        "pnpm missing script": (1, "ERR_PNPM_NO_SCRIPT  Missing script: typecheck\n", "no script typecheck"),
        "yarn berry missing script": (1, 'Usage Error: Couldn\'t find a script named "lint".\n', "no script lint"),
        "task missing": (200, 'task: Task "lint" does not exist\n', "no task lint"),
        "no go files": (1, "no Go files in /p\n", "no Go files"),
        "go matched no packages": (0, 'go: warning: "./..." matched no packages\n', "no Go packages"),
        "go too new": (1, "go: go.mod requires go >= 1.99 (running go 1.27.5; GOTOOLCHAIN=local)\n", "1.99"),
        "cargo no clippy": (101, "error: no such command: `clippy`\n", "clippy"),
        "cargo offline": (101, "error: no matching package named `anyhow` found\nlocation searched: crates.io index\n"
                               "note: offline mode (via `--offline`) can sometimes cause surprising resolution failures\n",
                          "not downloaded"),
        "rust pinned version missing": (1, "error: toolchain '1.98.0-aarch64-apple-darwin' is not installed\n", "1.98.0"),
        "gradle library not downloaded": (1, "> Could not resolve io.ktor:x:3.6.2.\n   > No cached version of io.ktor:x:3.6.2 "
                                             "available for offline mode.\n", "not downloaded"),
        "gradle plugin not downloaded": (1, "* Where:\nBuild file '/p/build.gradle.kts' line: 6\n\n* What went wrong:\nPlugin "
                                            "[id: 'org.springframework.boot', version: '4.2.1'] was not found in any of the "
                                            "following sources:\n", "org.springframework.boot is not downloaded"),
        "gradle build file fails": (1, "* Where:\nBuild file '/p/app/build.gradle.kts' line: 3\n\n* What went wrong:\nx\n",
                                    "build.gradle.kts does not load"),
        "gradle java version": (1, "> Cannot find a Java installation on your machine (Mac OS X) matching: {languageVersion=17, "
                                   "vendor=any vendor}.\n", "Java 17"),
        "android sdk missing": (1, "> SDK location not found. Define a valid SDK location\n", "ANDROID_HOME"),
        "eslint no config": (2, "ESLint couldn't find an eslint.config.(js|mjs|cjs) file.\n", "no config"),
        "eslint crash": (2, "Oops! Something went wrong! :(\n\nESLint: 10.0.0\n", "crashed"),
        "tsc no inputs": (2, "error TS18003: No inputs were found in config file 'tsconfig.json'.\n", "no input"),
        "tsc bad config": (1, "error TS5058: The specified path does not exist: 'x'.\n", "config"),
        "ruff config error": (2, "ruff failed\n  Cause: Failed to parse ruff.toml\n", "ruff"),
        "make program missing (bsd)": (2, "golangci-lint run\nmake: golangci-lint: No such file or directory\n"
                                         "make: *** [lint] Error 1\n", "command not found: golangci-lint"),
        "make program missing (gnu)": (2, "make[1]: golangci-lint: Command not found\n"
                                         "make[1]: *** [Makefile:2: lint] Error 127\n", "golangci-lint"),
        "make no rule (gnu)": (2, "make: *** No rule to make target 'lint'.  Stop.\n", "lint"),
        "npm spawn ENOENT": (1, "Error: spawn eslint ENOENT\n    at ChildProcess._handle.onexit\n",
                             "command not found: eslint"),
        "npm code ENOENT": (254, "npm error code ENOENT\nnpm error syscall open\n", "ENOENT"),
        "go toolchain download": (1, "go: downloading go1.99.0 (darwin/arm64)\n"
                                     "go: download go1.99.0 for darwin/arm64: toolchain not available\n",
                                  "Go toolchain"),
        "go modules offline": (1, "main.go:3:8: github.com/x/y@v1.0.0: module lookup disabled by GOPROXY=off\n",
                               "go mod download"),
        "silent failure": (1, "", "no output"),
        "usage": (2, "Usage: tool [options]\n", "usage"),
    }

    def test_findings_are_kept(self):
        for label, (rc, out) in self.FINDINGS.items():
            with self.subTest(label):
                self.assertEqual(cd.classify(R(rc, out), 120), ("findings", None))

    def test_broken_is_dropped(self):
        for label, (rc, out, needle) in self.BROKEN.items():
            with self.subTest(label):
                verdict, reason = cd.classify(R(rc, out), 120)
                self.assertEqual(verdict, "dropped")
                self.assertIn(needle, reason)
                self.assertTrue(reason.startswith(f"exit {rc}"), reason)

    def test_passed_and_runtime_failures(self):
        self.assertEqual(cd.classify(R(0, "All checks passed!\n"), 120), ("passed", None))
        self.assertEqual(cd.classify(R(0, ""), 120), ("passed", None))
        self.assertEqual(cd.classify(R(None, "", timed_out=True), 7), ("dropped", "timed out after 7s"))
        self.assertEqual(cd.classify(R(None, "", start_error="boom"), 1), ("dropped", "could not start: boom"))
        self.assertEqual(cd.classify(R(-9, "partial"), 1)[0], "dropped")


# ---------------------------------------------------------------- prove (fake tools)


class Prove(Base):
    def test_planted_broken_script_dropped_eslint_kept(self):
        if not shutil.which("npm"):
            self.skipTest("npm not on PATH")
        part = self.repo / "web"
        pkg(self.repo, "web/package.json", {"name": "w", "version": "1.0.0",
                                            "scripts": {"lint": "definitely-not-a-tool ."},
                                            "devDependencies": {"eslint": "10"}})
        write(part, "package-lock.json", "{}")
        write(part, "eslint.config.js", "export default []\n")
        write(part, "src/a.js", "x\n")
        # The project's own eslint (node_modules/.bin first on PATH, like the hook).
        tool(part / "node_modules" / ".bin", "eslint",
             'echo "$PWD/src/a.js"; echo "  1:1  error  x is not defined  no-undef"; exit 1')
        final = cd.prove(self.repo, cd.detect(self.repo, "web"))
        self.assertNotIn("skipped", final)
        self.assertEqual(final["commands"], {"lint": "eslint .", "lintFile": "eslint {file}"})
        self.assertEqual(final["proof"], {"lint": "findings", "lintFile": "findings"})
        self.assertEqual(len(final["dropped"]), 1)
        d = final["dropped"][0]
        self.assertEqual((d["slot"], d["command"]), ("lint", "npm run lint"))
        self.assertIn("command not found: definitely-not-a-tool", d["reason"])
        self.assertEqual(final["protectedFiles"], ["eslint.config.js"])
        self.assertNotIn("candidates", final)
        self.assertValidCustom(final)

    def test_only_broken_script_skips_part(self):
        if not shutil.which("npm"):
            self.skipTest("npm not on PATH")
        pkg(self.repo, "package.json", {"name": "w", "version": "1.0.0",
                                        "scripts": {"lint": "definitely-not-a-tool .", "test": "vitest"}})
        final = cd.prove(self.repo, cd.detect(self.repo, "."))
        self.assertTrue(final["skipped"])
        self.assertTrue(final["reason"].startswith("no checks found"))
        self.assertEqual([d["command"] for d in final["dropped"]], ["npm run lint"])

    def test_empty_folder_skipped(self):
        final = cd.prove(self.repo, cd.detect(self.repo, "."))
        self.assertEqual(final["skipped"], True)
        self.assertIn("no linter, type checker or task-runner target", final["reason"])
        self.assertEqual(final["dropped"], [])

    def test_rust_fake_tools(self):
        write(self.repo, "Cargo.toml", '[package]\nname = "x"\n')
        write(self.repo, "src/main.rs", "fn main() {}\n")
        write(self.repo, "rustfmt.toml", "")
        tool(self.bin, "cargo", 'case "$1" in\n'
                                '  check) exit 0;;\n'
                                '  clippy) echo "error: no such command: \\`clippy\\`"; exit 101;;\n'
                                '  fmt) echo "Diff in src/main.rs at line 1:"; exit 1;;\n'
                                'esac')
        tool(self.bin, "rustfmt", 'echo "got $*" >&2; exit 0')
        final = cd.prove(self.repo, cd.detect(self.repo, "."))
        self.assertEqual(final["commands"]["typecheck"], "cargo check")
        self.assertEqual(final["commands"]["lint"], "cargo fmt --check")
        self.assertEqual(final["proof"], {"typecheck": "passed", "lint": "findings",
                                          "lintFile": "passed", "test": "not-run"})
        self.assertEqual([(d["slot"], d["command"]) for d in final["dropped"]],
                         [("lint", "cargo clippy -- -D warnings")])
        self.assertEqual(final["protectedFiles"], ["rustfmt.toml"])
        self.assertValidCustom(final)

    def test_lintfile_runs_on_a_real_file(self):
        write(self.repo, "pyproject.toml", "[tool.ruff]\n")
        write(self.repo, "tests/test_a.py", "")
        write(self.repo, "pkg/core.py", "")
        write(self.repo, ".venv/lib/x.py", "")
        log = self.tmp / "ruff.log"
        tool(self.bin, "ruff", f'echo "$*" >> "{log}"; exit 0')
        final = cd.prove(self.repo, cd.detect(self.repo, "."))
        self.assertEqual(final["proof"], {"lint": "passed", "lintFile": "passed"})
        self.assertEqual(log.read_text().splitlines(), ["check .", "check pkg/core.py"])
        self.assertEqual(final["fileGlobs"], ["**/*.py", "**/*.pyi"])

    def test_lintfile_without_files_dropped(self):
        write(self.repo, "pyproject.toml", "[tool.ruff]\n")
        tool(self.bin, "ruff", "exit 0")
        final = cd.prove(self.repo, cd.detect(self.repo, "."))
        self.assertEqual(final["commands"], {"lint": "ruff check ."})
        self.assertEqual(final["dropped"], [{"slot": "lintFile", "command": "ruff check {file}",
                                             "reason": "no matching file to try it on"}])

    def test_missing_tools_and_timeout(self):
        write(self.repo, "pyproject.toml", "[tool.mypy]\n[tool.pyright]\n[tool.ruff]\n")
        write(self.repo, "a.py", "")
        tool(self.bin, "pyright", "sleep 60")
        tool(self.bin, "ruff", 'echo "a.py:1:1: F401 unused"; exit 1')
        # 5 s, not 1: on a busy machine the instant fake ruff could miss a 1 s limit
        with mock.patch.dict(os.environ, {"PATH": f"{self.bin}:/usr/bin:/bin"}):
            final = cd.prove(self.repo, cd.detect(self.repo, "."), timeout=5)
        reasons = {d["command"]: d["reason"] for d in final["dropped"]}
        self.assertIn("exit 127", reasons["mypy ."])
        self.assertEqual(reasons["pyright"], "timed out after 5s")
        self.assertNotIn("typecheck", final["commands"])
        self.assertEqual(final["proof"], {"lint": "findings", "lintFile": "findings"})

    def test_make_target_and_fallback(self):
        write(self.repo, "go.mod", "module x\n")
        write(self.repo, "Makefile", "lint:\n\t@echo 'main.go:3:1: exported func X should have comment'; exit 1\n")
        write(self.repo, "main.go", "package main\n")
        tool(self.bin, "go", 'echo "sh: go: command not found"; exit 127')
        tool(self.bin, "gofmt", "exit 0")
        final = cd.prove(self.repo, cd.detect(self.repo, "."))
        self.assertEqual(final["commands"]["lint"], "make lint")
        self.assertEqual(final["proof"]["lint"], "findings")
        self.assertIn("typecheck", [d["slot"] for d in final["dropped"]])

    def test_make_recipe_program_missing_falls_back(self):
        # R6/B1: make cannot start the recipe's program -> dropped, next candidate (go vet) used.
        write(self.repo, "go.mod", "module x\n")
        write(self.repo, "Makefile", "lint:\n\tgolangci-lint-missing run\n")
        write(self.repo, "main.go", "package main\n")
        tool(self.bin, "go", "exit 0")
        tool(self.bin, "gofmt", "exit 0")
        final = cd.prove(self.repo, cd.detect(self.repo, "."))
        self.assertEqual(final["commands"]["lint"], "go vet ./...")
        self.assertEqual(final["proof"]["lint"], "passed")
        d = [d for d in final["dropped"] if d["command"] == "make lint"]
        self.assertEqual(len(d), 1)
        self.assertIn("command not found: golangci-lint-missing", d[0]["reason"])

    def test_proof_env_offline_go_and_temp_caches_not_saved(self):
        # R7 + R8: proof runs offline Go with caches in a temp folder; the saved
        # commands carry none of it, and the temp folder is gone afterwards.
        write(self.repo, "go.mod", "module x\n")
        write(self.repo, "main.go", "package main\n")
        log = self.tmp / "env.log"
        keys = "GOTOOLCHAIN GOPROXY GOFLAGS CARGO_TARGET_DIR MYPY_CACHE_DIR RUFF_CACHE_DIR"
        tool(self.bin, "go", f'for k in {keys}; do eval "echo $k=\\$$k"; done > "{log}"; exit 0')
        tool(self.bin, "gofmt", "exit 0")
        with mock.patch.dict(os.environ, {"GOFLAGS": "-tags=x -mod=mod"}):
            final = cd.prove(self.repo, cd.detect(self.repo, "."))
        env = dict(ln.split("=", 1) for ln in log.read_text().splitlines())
        self.assertEqual(env["GOTOOLCHAIN"], "local")
        self.assertEqual(env["GOPROXY"], "off")
        self.assertEqual(env["GOFLAGS"], "-tags=x -mod=readonly")
        for k in ("CARGO_TARGET_DIR", "MYPY_CACHE_DIR", "RUFF_CACHE_DIR"):
            self.assertTrue(env[k] and not env[k].startswith(str(self.repo)), k)
            self.assertFalse(Path(env[k]).parent.exists(), "temp cache folder not deleted")
        saved = json.dumps({k: final[k] for k in ("commands", "fileGlobs")})
        for word in ("GOTOOLCHAIN", "GOPROXY", "GOFLAGS", "CACHE_DIR", "TARGET_DIR"):
            self.assertNotIn(word, saved)
        self.assertEqual(final["commands"]["typecheck"], cd.GO_BUILD)
        self.assertEqual(final["leftovers"], [])
        self.assertNotEqual(os.environ.get("GOPROXY"), "off")  # nothing leaked into this process

    def test_vendor_keeps_go_default_mod_flag(self):
        write(self.repo, "go.mod", "module x\n")
        write(self.repo, "vendor/modules.txt", "")
        env = cd.proof_env(self.repo, self.repo, self.tmp / "s")
        self.assertNotIn("-mod=readonly", env.get("GOFLAGS", ""))
        self.assertEqual(env["GOPROXY"], "off")

    def test_leftovers_reported_never_deleted(self):
        # R8: a file a proof run leaves behind is listed, and stays.
        write(self.repo, "pyproject.toml", "[tool.mypy]\n")
        write(self.repo, "src/a.py", "")
        git = ["git", "-c", "user.name=t", "-c", "user.email=t@t", "-c", "commit.gpgsign=false"]
        subprocess.run(git + ["init", "-q"], cwd=self.repo, check=True)
        subprocess.run(git + ["add", "-A"], cwd=self.repo, check=True)
        subprocess.run(git + ["commit", "-qm", "x"], cwd=self.repo, check=True)
        write(self.repo, "old.txt", "")  # already there: not a leftover
        tool(self.bin, "mypy", 'mkdir -p src/gen; touch build.info src/gen/x.py; exit 0')
        final = cd.prove(self.repo, cd.detect(self.repo, "."))
        self.assertEqual(final["proof"], {"typecheck": "passed"})
        self.assertEqual(final["leftovers"], ["build.info", "src/gen/"])
        self.assertTrue((self.repo / "build.info").exists())
        self.assertValidCustom(final)

    def test_leftovers_without_git_top_level_only(self):
        write(self.repo, "pyproject.toml", "[tool.mypy]\n")
        tool(self.bin, "mypy", "touch .tsbuildinfo; exit 0")
        final = cd.prove(self.repo, cd.detect(self.repo, "."))
        self.assertEqual(final["leftovers"], [".tsbuildinfo"])

    def test_leftovers_on_skipped_part(self):
        write(self.repo, "pyproject.toml", "[tool.mypy]\n")
        tool(self.bin, "mypy", "touch junk; exit 127")
        final = cd.prove(self.repo, cd.detect(self.repo, "."))
        self.assertTrue(final["skipped"])
        self.assertEqual(final["leftovers"], ["junk"])

    def test_same_command_runs_once(self):
        write(self.repo, "Makefile", "lint:\n\t@echo run >> count.txt\nvet:\n\t@true\n")
        tool(self.bin, "dummy", "exit 0")
        m = cd.detect(self.repo, ".")
        m["candidates"]["typecheck"] = ["make lint"]
        cd.prove(self.repo, m)
        self.assertEqual((self.repo / "count.txt").read_text(), "run\n")

    def test_commands_only_manifest(self):
        write(self.repo, "a.py", "")
        tool(self.bin, "mylint", "exit 0")
        final = cd.prove(self.repo, {"partRoot": ".", "name": "custom-root", "version": "1",
                                     "source": "custom", "language": "python",
                                     "commands": {"lint": "mylint .", "lintFile": "mylint {file}"},
                                     "fileGlobs": ["**/*.py"]})
        self.assertEqual(final["proof"], {"lint": "passed", "lintFile": "passed"})


# ---------------------------------------------------------------- prove (real Go)


@unittest.skipUnless(go_bin(), "no Go toolchain (set COOK_GO_BIN)")
class ProveGo(Base):
    def setUp(self):
        super().setUp()
        gocache = self.tmp / "gocache"
        env = {"PATH": f"{go_bin()}{os.pathsep}{os.environ['PATH']}", "GOTOOLCHAIN": "local",
               "GOCACHE": str(gocache), "GOPATH": str(self.tmp / "gopath"), "GOFLAGS": "-modcacherw"}
        self._go = mock.patch.dict(os.environ, env)
        self._go.start()

    def tearDown(self):
        self._go.stop()
        super().tearDown()

    def test_react_plus_go_backend(self):
        pkg(self.repo, "frontend/package.json", {"dependencies": {"react": "19"}})
        write(self.repo, "backend/go.mod", "module ex\n\ngo 1.22\n")
        write(self.repo, "backend/main.go",
              'package main\n\nimport "fmt"\n\nfunc main() {\n\tfmt.Printf("%d\\n")\n}\n')
        subprocess.run(["git", "init", "-q"], cwd=self.repo, check=True)
        self.assertEqual([p["root"] for p in cd.find_parts(self.repo)], ["backend", "frontend"])
        final = cd.prove(self.repo, cd.detect(self.repo, "backend"))
        self.assertEqual(final["commands"]["typecheck"], cd.GO_BUILD)
        self.assertEqual(final["proof"], {"typecheck": "passed", "lint": "findings",
                                          "lintFile": "findings", "test": "not-run"})
        self.assertEqual(final["commands"]["lint"], "go vet ./...")
        self.assertEqual(final["dropped"], [])
        self.assertEqual(final["fileGlobs"], ["**/*.go"])
        self.assertValidCustom(final)

    def test_proof_writes_nothing(self):
        # One main package: plain `go build ./...` would leave a binary named after the module.
        write(self.repo, "go.mod", "module api\n\ngo 1.22\n")
        write(self.repo, "main.go", "package main\n\nfunc main() {}\n")
        git = ["git", "-c", "user.name=t", "-c", "user.email=t@t", "-c", "commit.gpgsign=false"]
        subprocess.run(git + ["init", "-q"], cwd=self.repo, check=True)
        subprocess.run(git + ["add", "-A"], cwd=self.repo, check=True)
        subprocess.run(git + ["commit", "-qm", "x"], cwd=self.repo, check=True)
        final = cd.prove(self.repo, cd.detect(self.repo, "."))
        self.assertEqual(final["proof"]["typecheck"], "passed")
        st = subprocess.run(["git", "status", "--porcelain", "--ignored"], cwd=self.repo,
                            capture_output=True, text=True).stdout
        self.assertEqual(st, "")

    def test_go_only_with_makefile_clean(self):
        write(self.repo, "go.mod", "module ex\n\ngo 1.22\n")
        write(self.repo, "Makefile", "lint:\n\tgo vet ./...\n.PHONY: lint\n")
        write(self.repo, "cmd/app/main.go", "package main\n\nfunc main() {}\n")
        final = cd.prove(self.repo, cd.detect(self.repo, "."))
        self.assertEqual(final["commands"]["lint"], "make lint")
        self.assertEqual(final["proof"], {"typecheck": "passed", "lint": "passed",
                                          "lintFile": "passed", "test": "not-run"})
        self.assertIn("Makefile:lint", final["detectedFrom"])

    def test_go_unformatted_and_type_error(self):
        write(self.repo, "go.mod", "module ex\n\ngo 1.22\n")
        write(self.repo, "main.go", "package main\n\nfunc main() {\n  var x int = \"s\"\n}\n")
        final = cd.prove(self.repo, cd.detect(self.repo, "."))
        self.assertEqual(final["proof"]["typecheck"], "findings")
        self.assertEqual(final["proof"]["lintFile"], "findings")

    def test_go_without_go_files(self):
        write(self.repo, "go.mod", "module ex\n\ngo 1.22\n")
        final = cd.prove(self.repo, cd.detect(self.repo, "."))
        reasons = {d["command"]: d["reason"] for d in final["dropped"]}
        self.assertIn("no Go packages", reasons[cd.GO_BUILD])
        self.assertIn("no Go packages", reasons["go vet ./..."])
        self.assertEqual(reasons[cd.GOFMT_FILE], "no matching file to try it on")

    def test_go_too_new_for_toolchain(self):
        write(self.repo, "go.mod", "module ex\n\ngo 1.99\n")
        write(self.repo, "main.go", "package main\n\nfunc main() {}\n")
        final = cd.prove(self.repo, cd.detect(self.repo, "."))
        self.assertTrue(any("newer than the installed Go" in d["reason"] for d in final["dropped"]))
        self.assertNotIn("typecheck", final.get("commands", {}))


    def test_go_too_new_offline_even_when_auto(self):
        # R7: the user's GOTOOLCHAIN=auto would download go1.99; proof forces local and drops.
        write(self.repo, "go.mod", "module ex\n\ngo 1.99\n")
        write(self.repo, "main.go", "package main\n\nfunc main() {}\n")
        with mock.patch.dict(os.environ, {"GOTOOLCHAIN": "auto", "GOPROXY": "https://invalid.example"}):
            final = cd.prove(self.repo, cd.detect(self.repo, "."), timeout=30)
        reasons = [d["reason"] for d in final["dropped"]]
        self.assertTrue(any("newer than the installed Go" in r for r in reasons), reasons)
        self.assertFalse(any("timed out" in r for r in reasons), reasons)

    def gofmt_all(self):
        return cd.run(cd.GOFMT_ALL, self.repo, cd.tool_env(self.repo, self.repo), 60)

    def test_gofmt_all_skips_vendor_and_testdata(self):
        # R9: unformatted files under vendor/ and testdata/ are not the project's to fix.
        bad = "package x\nfunc  F( ) {}\n"
        write(self.repo, "go.mod", "module ex\n\ngo 1.22\n")
        write(self.repo, "main.go", "package main\n\nfunc main() {}\n")
        write(self.repo, "vendor/a/b.go", bad)
        write(self.repo, "testdata/c.go", bad)
        write(self.repo, "pkg/testdata/d.go", bad)
        write(self.repo, "_old/e.go", bad)
        res = self.gofmt_all()
        self.assertEqual((res.rc, res.output), (0, ""))
        write(self.repo, "pkg/f.go", bad)
        res = self.gofmt_all()
        self.assertEqual(res.rc, 1)
        self.assertEqual(res.output, "Would reformat: pkg/f.go\n")

    def test_gofmt_file_reports_format_and_vet(self):
        # B2: the file check reports gofmt AND go vet, not just the first failure.
        write(self.repo, "go.mod", "module ex\n\ngo 1.22\n")
        vet_bad = 'package main\n\nimport "fmt"\n\nfunc main() {\n\tfmt.Printf("%d\\n")\n}\n'
        write(self.repo, "main.go", vet_bad.replace("\tfmt", "  fmt"))
        env = cd.tool_env(self.repo, self.repo)
        res = cd.run(cd.GOFMT_FILE.replace("{file}", "main.go"), self.repo, env, 60)
        self.assertEqual(res.rc, 1)
        self.assertIn("Would reformat: main.go", res.output)
        self.assertIn("main.go:6", res.output)  # the vet finding too
        write(self.repo, "main.go", vet_bad)
        res = cd.run(cd.GOFMT_FILE.replace("{file}", "main.go"), self.repo, env, 60)
        self.assertEqual(res.rc, 1)
        self.assertNotIn("Would reformat", res.output)
        self.assertIn("main.go:6", res.output)
        write(self.repo, "main.go", "package main\n\nfunc main() {}\n")
        res = cd.run(cd.GOFMT_FILE.replace("{file}", "main.go"), self.repo, env, 60)
        self.assertEqual(res.rc, 0, res.output)


# ================================================================ v1.9.0


def git_commit(repo: Path) -> None:
    git = ["git", "-c", "user.name=t", "-c", "user.email=t@t", "-c", "commit.gpgsign=false"]
    subprocess.run(git + ["init", "-q"], cwd=repo, check=True)
    subprocess.run(git + ["add", "-A"], cwd=repo, check=True)
    subprocess.run(git + ["commit", "-qm", "x"], cwd=repo, check=True)


FLUTTER_PUBSPEC = ("name: app\nenvironment:\n  sdk: ^3.10.0\ndependencies:\n  flutter:\n    sdk: flutter\n"
                   "dev_dependencies:\n  flutter_lints: ^6.0.0\n")
DART_PUBSPEC = "name: demo\npublish_to: none\nenvironment:\n  sdk: ^3.10.0\n"


def xcodeproj(root: Path, rel: str, scheme: str | None = None) -> None:
    write(root, f"{rel}/project.pbxproj", "// !$*UTF8*$!\n{ }\n")
    if scheme:
        write(root, f"{rel}/xcshareddata/xcschemes/{scheme}.xcscheme", "<Scheme/>\n")


class FindPartsMobile(Base):
    def parts(self):
        return [(p["root"], p["kind"], p["markers"]) for p in cd.find_parts(self.repo)]

    def test_flutter_app_owns_ios_android_macos(self):
        write(self.repo, "pubspec.yaml", FLUTTER_PUBSPEC)
        xcodeproj(self.repo, "ios/Runner.xcodeproj")
        write(self.repo, "ios/Podfile", "")
        write(self.repo, "android/build.gradle", "")
        write(self.repo, "android/settings.gradle", "")
        write(self.repo, "android/app/build.gradle", "")
        xcodeproj(self.repo, "macos/Runner.xcodeproj")
        write(self.repo, "lib/main.dart", "void main() {}\n")
        self.assertEqual(self.parts(), [(".", "flutter", ["pubspec.yaml"])])

    def test_react_native_owns_ios_android(self):
        for dep in ("react-native", "expo"):
            with self.subTest(dep):
                shutil.rmtree(self.repo)
                self.repo.mkdir()
                pkg(self.repo, "package.json", {"dependencies": {dep: "1", "react": "19"}})
                xcodeproj(self.repo, "ios/App.xcodeproj")
                write(self.repo, "ios/Pods/Pods.xcodeproj/project.pbxproj", "")
                write(self.repo, "android/settings.gradle", "")
                write(self.repo, "server/go.mod", "module s\n")
                self.assertEqual(self.parts(), [(".", "react-native", ["package.json"]),
                                                ("server", "go", ["go.mod"])])

    def test_react_native_in_apps_is_never_web(self):
        pkg(self.repo, "apps/mobile/package.json", {"dependencies": {"react-native": "0.80", "react": "19"}})
        pkg(self.repo, "apps/site/package.json", {"dependencies": {"next": "16"}})
        self.assertEqual([(r, k) for r, k, _ in self.parts()],
                         [("apps/mobile", "react-native"), ("apps/site", "web")])

    def test_swiftpm_and_xcode_in_one_folder_is_one_part(self):
        write(self.repo, "mac/Package.swift", "// swift-tools-version: 6.0\n")
        xcodeproj(self.repo, "mac/Mac.xcodeproj")
        write(self.repo, "mac/Mac.xcworkspace/contents.xcworkspacedata", "")
        self.assertEqual(self.parts(), [("mac", "swift", ["Mac.xcodeproj", "Mac.xcworkspace", "Package.swift"])])

    def test_xcode_only_and_bundles_and_pods_skipped(self):
        xcodeproj(self.repo, "ios-app/App.xcodeproj")
        xcodeproj(self.repo, "Pods/Pods.xcodeproj")
        xcodeproj(self.repo, "Top.xcodeproj")  # a root marker, never its own part
        self.assertEqual(self.parts(), [(".", "swift", ["Top.xcodeproj"]),
                                        ("ios-app", "swift", ["App.xcodeproj"])])

    def test_android_gradle_root_owns_its_modules(self):
        write(self.repo, "settings.gradle.kts", "include(\":app\")\n")
        write(self.repo, "build.gradle.kts", "")
        write(self.repo, "app/build.gradle.kts", 'plugins { id("com.android.application") }\n')
        write(self.repo, "core/build.gradle", "")
        write(self.repo, "backend/go.mod", "module b\n")
        self.assertEqual(self.parts(), [(".", "android", ["build.gradle.kts", "settings.gradle.kts"]),
                                        ("backend", "go", ["go.mod"])])

    def test_gradle_module_without_settings_is_its_own_part(self):
        write(self.repo, "android/build.gradle", "android {\n}\n")
        pkg(self.repo, "web/package.json", {"dependencies": {"vite": "8"}})
        self.assertEqual([(r, k) for r, k, _ in self.parts()], [("android", "android"), ("web", "web")])

    def test_dart_package_and_pub_workspace(self):
        write(self.repo, "pubspec.yaml", "name: ws\nworkspace:\n  - packages/a\n")
        write(self.repo, "packages/a/pubspec.yaml", DART_PUBSPEC)
        self.assertEqual(self.parts(), [("packages/a", "dart", ["pubspec.yaml"])])

    def test_kinds(self):
        cases = {
            "pyproject.toml": ("", "python"), "go.mod": ("module x\n", "go"),
            "Cargo.toml": ("[package]\nname='x'\n", "rust"), "pubspec.yaml": (DART_PUBSPEC, "dart"),
            "Package.swift": ("", "swift"), "build.gradle": ("", "jvm"),
        }
        for marker, (text, kind) in cases.items():
            with self.subTest(marker):
                self.assertEqual(cd.part_kind(write(self.tmp / marker.replace(".", "_"), marker, text).parent),
                                 kind)
        pkg(self.tmp, "node/package.json", {"dependencies": {"express": "5"}})
        self.assertEqual(cd.part_kind(self.tmp / "node"), "node")
        pkg(self.tmp, "both/package.json", {"dependencies": {"react": "19"}})
        write(self.tmp, "both/requirements.txt", "")
        self.assertEqual(cd.part_kind(self.tmp / "both"), "web")
        self.assertEqual(cd.part_kind(self.tmp / "nothing"), "unknown")


class DetectMobile(Base):
    def test_dart_package(self):
        write(self.repo, "pubspec.yaml", DART_PUBSPEC)
        write(self.repo, "analysis_options.yaml", "include: package:lints/recommended.yaml\n")
        write(self.repo, "test/a_test.dart", "")
        m = cd.detect(self.repo, ".")
        self.assertEqual(m["candidates"], {"lint": ["dart analyze"], "lintFile": ["dart analyze {file}"],
                                           "format": [cd.DART_FORMAT], "test": ["dart test"]})
        self.assertEqual((m["kind"], m["language"], m["fileGlobs"]), ("dart", "dart", ["**/*.dart"]))
        self.assertEqual(m["protectedFiles"], ["analysis_options.yaml"])
        self.assertNotIn("offered", m)

    def test_flutter_app(self):
        write(self.repo, "pubspec.yaml", FLUTTER_PUBSPEC)
        write(self.repo, "test/widget_test.dart", "")
        c = cd.detect(self.repo, ".")["candidates"]
        self.assertEqual(c["lint"], ["flutter analyze", "dart analyze"])
        self.assertEqual(c["test"], ["flutter test"])
        self.assertEqual(cd.detect(self.repo, ".")["kind"], "flutter")

    def test_swiftpm_with_configs(self):
        write(self.repo, "Package.swift", "// swift-tools-version: 6.0\n")
        write(self.repo, ".swiftlint.yml", "")
        write(self.repo, ".swift-format", "{}")
        (self.repo / "Tests").mkdir()
        m = cd.detect(self.repo, ".")
        self.assertEqual(m["candidates"], {
            "typecheck": ["swift build"], "lint": ["swiftlint lint --quiet"],
            "lintFile": ["swiftlint lint --quiet {file}"], "format": [cd.SWIFT_FORMAT], "test": ["swift test"]})
        self.assertEqual(m["protectedFiles"], [".swiftlint.yml", ".swift-format"])
        self.assertEqual((m["kind"], m["language"]), ("swift", "swift"))

    def test_swiftpm_without_configs_only_builds(self):
        write(self.repo, "Package.swift", "")
        self.assertEqual(cd.detect(self.repo, ".")["candidates"], {"typecheck": ["swift build"]})

    def test_xcode_only_no_typecheck_offers_xcodebuild_off(self):
        xcodeproj(self.repo, "App.xcodeproj", scheme="App Release")
        write(self.repo, ".swiftlint.yml", "")
        m = cd.detect(self.repo, ".")
        self.assertNotIn("typecheck", m["candidates"])
        self.assertEqual(m["candidates"]["lint"], ["swiftlint lint --quiet"])
        (offer,) = m["offered"]
        self.assertEqual(offer["command"], "xcodebuild build -quiet -project App.xcodeproj -scheme 'App Release'")
        self.assertEqual((offer["slot"], offer["default"], offer["available"]), ("typecheck", "off", False))
        write(self.repo, "App.xcworkspace/contents.xcworkspacedata", "")
        self.assertIn("-workspace App.xcworkspace", cd.detect(self.repo, ".")["offered"][0]["command"])
        write(self.repo, "Package.swift", "")
        self.assertNotIn("offered", cd.detect(self.repo, "."))

    def test_android(self):
        write(self.repo, "settings.gradle.kts", "")
        write(self.repo, "build.gradle.kts", 'plugins { id("io.gitlab.arturbosch.detekt") }\n')
        write(self.repo, "app/build.gradle.kts", 'plugins { id("org.jlleitschuh.gradle.ktlint") }\n')
        write(self.repo, "config/detekt/detekt.yml", "")
        write(self.repo, "gradle/libs.versions.toml", '[plugins]\na = { id = "com.android.application" }\n')
        write(self.repo, "gradlew", "")
        m = cd.detect(self.repo, ".")
        self.assertEqual(m["candidates"], {"lint": ["./gradlew lint", "./gradlew ktlintCheck", "./gradlew detektMain", "./gradlew detekt"],
                                           "test": ["./gradlew test"]})
        self.assertNotIn("lintFile", m["candidates"])  # M2: never per edit
        self.assertEqual((m["kind"], m["language"]), ("android", "kotlin"))
        self.assertEqual(m["protectedFiles"], ["config/detekt/detekt.yml"])

    def test_gradle_server_is_not_android(self):
        """F1: `lint` is an Android task; a server gets a compile check instead."""
        write(self.repo, "settings.gradle.kts", 'include(":api")\n')
        write(self.repo, "build.gradle.kts", 'plugins { kotlin("jvm") version "2.5.0" apply false }\n')
        write(self.repo, "api/build.gradle.kts", 'plugins { id("org.springframework.boot") }\n')
        write(self.repo, "gradlew", "")
        m = cd.detect(self.repo, ".")
        self.assertEqual((m["kind"], m["language"]), ("jvm", "kotlin"))
        self.assertEqual(m["candidates"], {"typecheck": ["./gradlew testClasses"], "test": ["./gradlew test"]})
        self.assertEqual([(p["root"], p["kind"]) for p in cd.find_parts(self.repo)], [(".", "jvm")])

    def test_kotlin_or_only_java(self):
        """v1.25.0: a Java project with .kts build files is not a Kotlin project."""
        write(self.repo, "build.gradle.kts", "plugins { java }\n")
        write(self.repo, "src/main/java/A.java", "class A {}\n")
        write(self.repo, "build/gen/A.kt", "")
        self.assertFalse(cd.uses_kotlin(self.repo))
        write(self.repo, "gradle/libs.versions.toml", '[plugins]\nk = { id = "org.jetbrains.kotlin.jvm" }\n')
        self.assertTrue(cd.uses_kotlin(self.repo))
        write(self.repo, "gradle/libs.versions.toml", "")
        write(self.repo, "lib/src/main/kotlin/A.kt", "")
        self.assertTrue(cd.uses_kotlin(self.repo))

    def test_gradle_tasks(self):
        for build, want in (
                ('plugins { kotlin("jvm") }', ("testClasses", [], ["test"])),
                ('plugins { kotlin("multiplatform") }', ("jvmTestClasses", [], ["allTests"])),
                ('plugins { kotlin("multiplatform"); id("io.gitlab.arturbosch.detekt") }',
                 ("jvmTestClasses", ["detektJvmMain"], ["allTests"])),
                ('plugins { kotlin("multiplatform"); id("dev.detekt") }', ("jvmTestClasses", ["detektMainJvm"], ["allTests"])),
                ('plugins { kotlin("jvm"); id("io.gitlab.arturbosch.detekt"); id("org.jlleitschuh.gradle.ktlint") }',
                 ("testClasses", ["ktlintCheck", "detektMain"], ["test"])),
                ('plugins { id("com.android.application"); id("com.diffplug.spotless") }\nspotless { kotlin { ktlint() } }',
                 ("", ["lint", "spotlessCheck"], ["test"]))):
            with self.subTest(build):
                write(self.repo, "build.gradle.kts", build)
                self.assertEqual(cd.gradle_tasks(self.repo), want)

    def test_android_signals(self):
        for rel, text in (("build.gradle", "apply plugin: 'com.android.library'\n"),
                          ("app/build.gradle.kts", "plugins { alias(libs.plugins.android.application) }\n"),
                          ("gradle/libs.versions.toml", 'x = { id = "com.android.library" }\n'),
                          ("app/src/main/AndroidManifest.xml", "<manifest/>\n")):
            with self.subTest(rel):
                d = self.tmp / rel.replace("/", "_")
                write(d, "build.gradle", "")
                write(d, rel, text)
                self.assertEqual(cd.part_kind(d), "android")

    def test_rust_workspace_crates_are_not_parts(self):
        """v1.24.0: the workspace root's commands already check every crate."""
        write(self.repo, "Cargo.toml", '[workspace]\nmembers = ["core", "packages/*"]\nexclude = ["packages/fuzz"]\n')
        for d in ("core", "packages/a", "packages/fuzz", "other"):
            write(self.repo, f"{d}/Cargo.toml", '[package]\nname = "x"\n')
        write(self.repo, "packages/ui/package.json", "{}")
        self.assertEqual([p["root"] for p in cd.find_parts(self.repo)],
                         [".", "other", "packages/fuzz", "packages/ui"])

    def test_rust_edition(self):
        """F2: rustfmt alone assumes 2015, so cook must pass the real edition."""
        pkg_ws = '[package]\nname = "a"\nedition.workspace = true\n'
        write(self.repo, "Cargo.toml", '[workspace]\nmembers = ["crates/*"]\n[workspace.package]\nedition = "2024"\n')
        write(self.repo, "crates/a/Cargo.toml", pkg_ws)
        write(self.repo, "crates/b/Cargo.toml", '[package]\nname = "b"\n')
        self.assertEqual(cd._rust_edition(self.repo / "crates/a"), "2024")
        self.assertEqual(cd._rust_edition(self.repo / "crates/b"), "2015")
        self.assertEqual(cd._rust_edition(self.repo), "2024")
        write(self.tmp, "lone/Cargo.toml", pkg_ws)
        write(self.tmp, "lone/.git/HEAD", "")
        self.assertEqual(cd._rust_edition(self.tmp / "lone"), "2021")

    def test_android_without_wrapper_or_plugins(self):
        write(self.repo, "build.gradle", "apply plugin: 'com.android.application'\n")
        m = cd.detect(self.repo, ".")
        self.assertEqual(m["candidates"], {"lint": ["gradle lint"], "test": ["gradle test"]})
        self.assertEqual(m["language"], "java")

    def test_react_native_scripts(self):
        pkg(self.repo, "package.json", {
            "scripts": {"lint": "eslint .", "tsc": "tsc --noEmit", "test": "jest"},
            "dependencies": {"react-native": "0.80"}, "devDependencies": {"eslint": "9", "typescript": "5"}})
        write(self.repo, "eslint.config.js", "export default []\n")
        write(self.repo, "tsconfig.json", "{}")
        m = cd.detect(self.repo, ".")
        self.assertEqual(m["candidates"]["typecheck"], ["npm run tsc", "tsc --noEmit"])
        self.assertEqual(m["candidates"]["lint"], ["npm run lint", "eslint ."])
        self.assertEqual(m["candidates"]["test"], ["npm run test"])
        self.assertEqual((m["kind"], m["language"]), ("react-native", "typescript"))


class ShortcutNames(Base):
    def cands(self, scripts):
        pkg(self.repo, "package.json", {"scripts": scripts})
        return cd.detect(self.repo, ".")["candidates"]

    def test_wider_names(self):
        c = self.cands({"check": "biome check .", "lint:check": "eslint .", "type-check": "tsc",
                        "types": "tsc -p .", "tsc": "tsc"})
        self.assertEqual(c["lint"], ["npm run lint:check", "npm run check"])
        self.assertEqual(c["typecheck"], ["npm run type-check", "npm run tsc", "npm run types"])

    def test_format_check_preferred(self):
        c = self.cands({"format": "prettier --check .", "fmt:check": "x", "format:check": "prettier -c ."})
        self.assertEqual(c["format"], ["npm run format:check", "npm run fmt:check", "npm run format"])

    def test_bare_format_only_when_check_only(self):
        for cmd, kept in (("prettier --write .", False), ("prettier --check .", True),
                          ("prettier --list-different .", True), ("prettier -l src", True),
                          ("biome format --write .", False)):
            with self.subTest(cmd):
                self.assertEqual("format" in self.cands({"format": cmd}), kept)

    def test_makefile_format_reads_recipe(self):
        write(self.repo, "Makefile", "format:\n\tswift format --in-place -r .\nfmt-check:\n\tgofmt -l .\n")
        self.assertEqual(cd.detect(self.repo, ".")["candidates"]["format"], ["make fmt-check"])
        write(self.repo, "Makefile", "format:\n\truff format --check .\n")
        self.assertEqual(cd.detect(self.repo, ".")["candidates"]["format"], ["make format"])

    def test_taskfile_bare_format_not_trusted(self):
        write(self.repo, "Taskfile.yml", "version: '3'\ntasks:\n  format:\n    cmds: [x]\n"
                                         "  format:check:\n    cmds: [y]\n")
        self.assertEqual(cd.detect(self.repo, ".")["candidates"]["format"], ["task format:check"])


class CountIssues(unittest.TestCase):
    def test_eslint_ruff_swiftlint_tsc(self):
        out = ("/p/src/a.ts\n  3:7  error  'x' is unused  no-unused-vars\n  4:1  warning  any  "
               "@typescript-eslint/no-explicit-any\n  9:1  error  'y' is unused  no-unused-vars\n\n"
               "src/b.ts(3,7): error TS2322: Type 'string' is not assignable.\n"
               "S608 Possible SQL injection\n --> db.py:41:5\n"
               "/p/X.swift:2:17: warning: Force Unwrapping Violation: avoid (force_unwrapping)\n")
        self.assertEqual(cd.count_issues(out), {"total": 6, "byRule": {
            "no-unused-vars": 2, "@typescript-eslint/no-explicit-any": 1, "S608": 1, "TS2322": 1,
            "force_unwrapping": 1}})

    def test_unparsed_and_vendored(self):
        self.assertEqual(cd.count_issues("make: *** [lint] Error 1\n"), {"total": 0, "byRule": {}})
        out = "node_modules/x/a.js:1:1: error bad (r)\nsrc/a.js:1:1: error bad (r)\n"
        self.assertEqual(cd.count_issues(out)["total"], 1)

    def test_gofmt_with_command(self):
        self.assertEqual(cd.count_issues("main.go\n", "gofmt -l .")["total"], 1)
        self.assertEqual(cd.count_issues("\x1b[31mWould reformat: a.py\x1b[0m\n")["total"], 1)


class ProveIssuesAndRewrites(Base):
    def test_issues_recorded_per_whole_project_slot(self):
        write(self.repo, "pyproject.toml", "[tool.ruff]\n[tool.mypy]\n")
        write(self.repo, "a.py", "")
        tool(self.bin, "ruff", 'echo "F401 unused"; echo " --> a.py:1:1"; echo "F401 unused"; '
                               'echo " --> a.py:2:1"; echo "S608 sql"; echo " --> a.py:3:1"; exit 1')
        tool(self.bin, "mypy", 'echo "something broke in a way nobody parses"; exit 1')
        final = cd.prove(self.repo, cd.detect(self.repo, "."))
        self.assertEqual(final["proof"], {"typecheck": "findings", "lint": "findings", "lintFile": "findings"})
        self.assertEqual(final["issues"], {"lint": {"total": 3, "byRule": {"F401": 2, "S608": 1},
                                                    "source": "proof"}})  # mypy unreadable: no entry
        self.assertValidCustom(final)

    def test_passed_counts_zero(self):
        write(self.repo, "pyproject.toml", "[tool.ruff]\n")
        tool(self.bin, "ruff", "exit 0")
        final = cd.prove(self.repo, cd.detect(self.repo, "."))
        self.assertEqual(final["issues"], {"lint": {"total": 0, "byRule": {}, "source": "proof"}})

    def test_proof_command(self):
        self.assertEqual(cd.proof_command("./gradlew lint"), "./gradlew --offline lint")
        self.assertEqual(cd.proof_command("gradle detekt"), "gradle --offline detekt")
        self.assertEqual(cd.proof_command("flutter analyze"), "flutter analyze --no-pub")
        self.assertEqual(cd.proof_command("flutter analyze --no-pub"), "flutter analyze --no-pub")
        self.assertEqual(cd.proof_command("make lint"), "make lint")

    def test_android_fake_gradlew_offline_in_proof_only(self):
        write(self.repo, "settings.gradle", "")
        write(self.repo, "build.gradle", "android {\n}\n")
        log = self.tmp / "gradlew.log"
        tool(self.repo, "gradlew", f'echo "$*" >> "{log}"\n'
                                   'echo "app/src/main/java/A.kt:3:5: warning: Unused [UnusedVariable]"; exit 1')
        final = cd.prove(self.repo, cd.detect(self.repo, "."))
        self.assertEqual(final["commands"], {"lint": "./gradlew lint", "test": "./gradlew test"})
        self.assertEqual(final["proof"], {"lint": "findings", "test": "not-run"})
        self.assertEqual(log.read_text().splitlines(), ["--offline lint"])
        self.assertEqual(final["issues"]["lint"]["total"], 1)
        self.assertValidCustom(final)

    def test_gradle_missing_task_dropped(self):
        write(self.repo, "build.gradle", "android {\n}\n")
        tool(self.repo, "gradlew", 'echo "Task \'lint\' not found in root project \'x\'."; exit 1')
        final = cd.prove(self.repo, cd.detect(self.repo, "."))
        self.assertTrue(final["skipped"])
        self.assertIn("Gradle has no task lint", final["dropped"][0]["reason"])

    def test_flutter_fake_tool(self):
        # Flutter is simulated: a fake `flutter` on PATH; dart analyze <file> is faked too.
        write(self.repo, "pubspec.yaml", FLUTTER_PUBSPEC)
        write(self.repo, "lib/main.dart", "void main() {}\n")
        log = self.tmp / "flutter.log"
        tool(self.bin, "flutter", f'echo "$*" >> "{log}"\n'
                                  'echo "  error - lib/main.dart:1:1 - Bad thing. - some_rule"; exit 1')
        tool(self.bin, "dart", "exit 0")
        final = cd.prove(self.repo, cd.detect(self.repo, "."))
        self.assertEqual(final["commands"]["lint"], "flutter analyze")
        self.assertEqual(log.read_text().splitlines(), ["analyze --no-pub"])
        self.assertEqual(final["proof"], {"lint": "findings", "lintFile": "passed", "format": "passed"})
        self.assertEqual(final["kind"], "flutter")
        self.assertValidCustom(final)

    def test_flutter_missing_falls_back_to_dart(self):
        write(self.repo, "pubspec.yaml", FLUTTER_PUBSPEC)
        write(self.repo, "lib/main.dart", "")
        tool(self.bin, "dart", "exit 0")
        with mock.patch.dict(os.environ, {"PATH": f"{self.bin}:/usr/bin:/bin"}):
            final = cd.prove(self.repo, cd.detect(self.repo, "."))
        self.assertEqual(final["commands"]["lint"], "dart analyze")
        self.assertEqual(final["dropped"][0]["command"], "flutter analyze")

    def test_react_native_fake_tools(self):
        if not shutil.which("npm"):
            self.skipTest("npm not on PATH")
        pkg(self.repo, "package.json", {"name": "rn", "version": "1.0.0",
                                        "scripts": {"lint": "eslint .", "tsc": "tsc --noEmit", "test": "jest"},
                                        "dependencies": {"react-native": "0.80"},
                                        "devDependencies": {"eslint": "9", "typescript": "5"}})
        write(self.repo, "package-lock.json", "{}")
        write(self.repo, "eslint.config.js", "export default []\n")
        write(self.repo, "tsconfig.json", "{}")
        write(self.repo, "App.tsx", "x\n")
        write(self.repo, "android/build.gradle", "")
        bin_ = self.repo / "node_modules" / ".bin"
        tool(bin_, "eslint", 'echo "$PWD/App.tsx"; echo "  1:1  error  x is not defined  no-undef"; exit 1')
        tool(bin_, "tsc", "exit 0")
        self.assertEqual([p["kind"] for p in cd.find_parts(self.repo)], ["react-native"])
        final = cd.prove(self.repo, cd.detect(self.repo, "."))
        self.assertEqual(final["commands"], {"typecheck": "npm run tsc", "lint": "npm run lint",
                                             "lintFile": "eslint {file}", "test": "npm run test"})
        self.assertEqual(final["issues"]["lint"], {"total": 1, "byRule": {"no-undef": 1}, "source": "proof"})
        self.assertValidCustom(final)


class ProveOther(Base):
    def test_whole_and_file_command(self):
        write(self.repo, "pyproject.toml", "")
        write(self.repo, "pkg/a.py", "")
        write(self.repo, "tests/test_a.py", "")
        log = self.tmp / "biome.log"
        tool(self.bin, "biome", f'echo "$*" >> "{log}"; echo "pkg/a.py:1:1: error bad (lint/x)"; exit 1')
        r = cd.prove_other(self.repo, ".", "biome check .", "biome check {file}")
        self.assertEqual((r["command"], r["lintFile"], r["ok"]), ("biome check .", "biome check {file}", True))
        self.assertEqual(r["proof"], {"lint": "findings", "lintFile": "findings"})
        self.assertEqual(r["issues"], {"lint": {"total": 1, "byRule": {"lint/x": 1}, "source": "proof"}})
        self.assertEqual(log.read_text().splitlines(), ["check .", "check pkg/a.py"])
        self.assertEqual((r["dropped"], r["fileGlobs"], r["leftovers"]), ([], ["**/*.py", "**/*.pyi"], []))

    def test_broken_command_dropped_with_reason(self):
        write(self.repo, "a.py", "")
        r = cd.prove_other(self.repo, ".", "definitely-not-a-tool .", "definitely-not-a-tool {file}",
                           slot="format", globs=["**/*.py"])
        self.assertEqual((r["command"], r["lintFile"], r["ok"]), (None, None, False))
        self.assertEqual([d["slot"] for d in r["dropped"]], ["format", "lintFile"])
        self.assertIn("command not found: definitely-not-a-tool", r["dropped"][0]["reason"])

    def test_file_form_needs_placeholder_and_a_file(self):
        tool(self.bin, "mylint", "exit 0")
        r = cd.prove_other(self.repo, ".", "mylint .", "mylint")
        self.assertEqual(r["command"], "mylint .")
        self.assertIn("needs {file}", r["dropped"][0]["reason"])
        r = cd.prove_other(self.repo, ".", "mylint .", "mylint {file}", globs=["**/*.zig"])
        self.assertEqual(r["dropped"][0]["reason"], "no matching file to try it on")
        self.assertTrue(r["ok"])

    def test_test_slot_never_runs(self):
        r = cd.prove_other(self.repo, ".", "touch ran.txt", slot="test")
        self.assertEqual((r["command"], r["proof"]), ("touch ran.txt", {"test": "not-run"}))
        self.assertFalse((self.repo / "ran.txt").exists())
        self.assertFalse(cd.prove_other(self.repo, ".", "  ")["ok"])


class ReadHarness(Base):
    def test_everything(self):
        cook = {"type": "command", "command": "python3 $HOME/.claude/skills/cook/scripts/cook_hook.py post"}
        write(self.repo, ".claude/settings.json", json.dumps({"hooks": {
            "PostToolUse": [{"matcher": "Edit|Write", "hooks": [
                {"type": "command", "command": "ruff check --fix $FILE"}, cook,
                {"type": "command", "command": "npx prettier --write ."}]}],
            "PreToolUse": [{"matcher": "Bash", "hooks": [{"type": "command", "command": "./block-rm.sh"}]}],
            "Stop": [{"hooks": [{"type": "command", "command": "pytest -q"}, {"type": "command",
                                                                              "command": "tsc --noEmit"}]}]}}))
        write(self.repo, ".claude/settings.local.json", json.dumps({"hooks": {
            "Stop": [{"hooks": [{"type": "command", "command": "say done"}]}]}}))
        write(self.repo, "api/.claude/settings.json", json.dumps({"hooks": {"Stop": [{"hooks": [
            {"type": "command", "command": "never-read"}]}]}}))
        write(self.repo, ".editorconfig", "root = true\n")
        write(self.repo, "api/pyproject.toml", "[tool.ruff.format]\nquote-style='single'\n")
        write(self.repo, ".prettierrc", "{}")
        write(self.repo, ".pre-commit-config.yaml", "repos:\n- repo: x\n  hooks:\n  - id: ruff\n"
                                                    "  - id: ruff-format\n  - id: ruff\n")
        write(self.repo, ".husky/pre-commit", "# eslint is old\nnpx lint-staged\nnpm run tsc\n")
        write(self.repo, "api/lefthook.yml", "pre-commit:\n  commands:\n    lint:\n      run: mypy . && pytest\n")
        write(self.repo, ".github/workflows/ci.yml",
              "jobs:\n  t:\n    steps:\n      - uses: actions/checkout@v5\n      - run: pnpm install\n"
              "      - name: checks\n        run: |\n          pnpm tsc --noEmit\n          uv run pytest\n"
              "      - run: echo done\n")
        write(self.repo, ".github/workflows/release.yml", "jobs:\n  r:\n    steps:\n      - run: echo hi\n")
        write(self.repo, "CLAUDE.md", "use Biome\n")
        write(self.repo, "api/AGENTS.md", "")
        write(self.repo, "api/.claude/rules/py.md", "")
        write(self.repo, ".claude/rules/a/b.md", "")
        h = cd.read_harness(self.repo, "api")
        self.assertEqual(h["claudeHooks"], [
            {"event": "PostToolUse", "command": "ruff check --fix $FILE", "matcher": "Edit|Write",
             "source": ".claude/settings.json", "job": "lint"},
            {"event": "PostToolUse", "command": "npx prettier --write .", "matcher": "Edit|Write",
             "source": ".claude/settings.json", "job": "format"},
            {"event": "PreToolUse", "command": "./block-rm.sh", "matcher": "Bash",
             "source": ".claude/settings.json", "job": "guard"},
            {"event": "Stop", "command": "pytest -q", "matcher": None, "source": ".claude/settings.json",
             "job": "test"},
            {"event": "Stop", "command": "tsc --noEmit", "matcher": None, "source": ".claude/settings.json",
             "job": "typecheck"},
            {"event": "Stop", "command": "say done", "matcher": None, "source": ".claude/settings.local.json",
             "job": "other"}])
        self.assertTrue(h["editorconfig"])
        self.assertEqual(h["formatter"], {"tool": "ruff format", "source": "api/pyproject.toml:tool.ruff.format"})
        self.assertEqual(h["commitChecks"], [
            {"tool": "pre-commit", "runs": ["ruff", "ruff-format"], "source": ".pre-commit-config.yaml"},
            {"tool": "husky", "runs": ["lint-staged", "tsc"], "source": ".husky/pre-commit"},
            {"tool": "lefthook", "runs": ["mypy", "pytest"], "source": "api/lefthook.yml"}])
        self.assertEqual(h["ciChecks"], [{"workflow": ".github/workflows/ci.yml", "runs": ["tsc", "pytest"]}])
        self.assertEqual(h["instructionFiles"], ["CLAUDE.md", ".claude/rules/a/b.md", "api/AGENTS.md",
                                                 "api/.claude/rules/py.md"])

    def test_empty_repo_and_formatter_fallbacks(self):
        self.assertEqual(cd.read_harness(self.repo, "."), {
            "claudeHooks": [], "editorconfig": False, "formatter": {"tool": None, "source": None},
            "commitChecks": [], "ciChecks": [], "instructionFiles": []})
        cases = [("biome.json", "{}", "biome", "biome.json"),
                 ("package.json", '{"prettier": {}}', "prettier", "package.json:prettier"),
                 ("pyproject.toml", "[tool.black]\n", "black", "pyproject.toml:tool.black"),
                 ("ruff.toml", "[format]\n", "ruff format", "ruff.toml"),
                 (".swift-format", "{}", "swift-format", ".swift-format"),
                 ("analysis_options.yaml", "formatter:\n  page_width: 100\n", "dart format",
                  "analysis_options.yaml:formatter")]
        for name, text, tool_, source in cases:
            with self.subTest(name):
                shutil.rmtree(self.repo)
                write(self.repo, name, text)
                self.assertEqual(cd.read_harness(self.repo, ".")["formatter"], {"tool": tool_, "source": source})
        shutil.rmtree(self.repo)
        write(self.repo, "biome.json", '{"formatter": {"enabled": false}}')
        self.assertIsNone(cd.read_harness(self.repo, ".")["formatter"]["tool"])

    def test_bad_settings_ignored(self):
        write(self.repo, ".claude/settings.json", "{not json")
        write(self.repo, ".claude/settings.local.json", json.dumps({"hooks": {"Stop": "x", "Post": [1, {}]}}))
        self.assertEqual(cd.read_harness(self.repo, ".")["claudeHooks"], [])

    def test_hook_job_table(self):
        for cmd, job in (("swiftlint lint --quiet", "lint"), ("dart format .", "format"),
                         ("swift build", "typecheck"), ("flutter test", "test"), ("echo hi", "other"),
                         ("biome check --write", "lint"), ("make lint", "lint")):
            with self.subTest(cmd):
                self.assertEqual(cd.hook_job("PostToolUse", cmd), job)
        self.assertEqual(cd.hook_job("PreToolUse", "eslint ."), "guard")


def ast_grep_bin() -> str | None:
    env = os.environ.get("COOK_AST_GREP_BIN")
    if env and Path(env).is_file():
        return env
    return shutil.which("ast-grep")


class FloorEvidence(Base):
    RULES = COOK_ROOT / "stacks" / "python" / "floor" / "rules"

    def rules(self):
        d = self.tmp / "rules"
        write(d, "subprocess-needs-timeout.yml", "id: proc-timeout\nlanguage: python\n")
        write(d, "shell-true.yml", "id: shell-true\n---\nid: shell-true-2\n")
        write(d, "README.md", "id: not-a-rule\n")
        return d

    def test_no_ast_grep(self):
        env = {"PATH": f"{self.bin}:/usr/bin:/bin"}
        self.assertEqual(cd.floor_evidence(self.repo, self.rules(), env),
                         {"_unavailable": "ast-grep not installed; floor evidence shown after install"})

    def test_fake_ast_grep_grouped_by_rule_file(self):
        rules = self.rules()
        log = self.tmp / "sg.log"
        hits = [{"ruleId": "proc-timeout", "file": f"jobs{i}.py", "range": {"start": {"line": i}}}
                for i in (4, 0, 2, 3)]
        hits += [{"ruleId": "shell-true-2", "file": "a.py", "range": {"start": {"line": 9}}},
                 {"ruleId": "unknown-rule", "file": "b.py", "range": {"start": {"line": 0}}}, {"bad": 1}]
        tool(self.repo / ".venv" / "bin", "ast-grep",
             f'echo "$*" > "{log}"; cat "$4" >> "{log}"; echo \'{json.dumps(hits)}\'; exit 1')
        ev = cd.floor_evidence(self.repo, rules, {"PATH": "/usr/bin:/bin"})
        self.assertEqual(ev, {"floor.shell-true": ["a.py:10"],
                              "floor.subprocess-needs-timeout": ["jobs0.py:1", "jobs2.py:3", "jobs3.py:4"],
                              "floor.unknown-rule": ["b.py:1"]})
        args, cfg = log.read_text().split("\n", 1)
        self.assertTrue(args.startswith("scan --json -c "))
        self.assertIn(json.dumps(str(rules.resolve())), cfg)
        self.assertFalse(Path(args.split()[-1]).exists(), "temp sgconfig left behind")

    def test_broken_and_slow_ast_grep(self):
        tool(self.bin, "ast-grep", 'echo "Error: bad rule" >&2; exit 2')
        self.assertEqual(cd.floor_evidence(self.repo, self.rules()), {"_unavailable": "ast-grep failed: Error: bad rule"})
        tool(self.bin, "ast-grep", "sleep 5")
        self.assertEqual(cd.floor_evidence(self.repo, self.rules(), timeout=1),
                         {"_unavailable": "ast-grep timed out after 1s"})

    @unittest.skipUnless(ast_grep_bin(), "no ast-grep (set COOK_AST_GREP_BIN)")
    def test_real_ast_grep_python_floor(self):
        write(self.repo, "jobs.py", "import subprocess\nsubprocess.run(['ls'])\n\n\n"
                                    "subprocess.call('x', shell=True)\n")
        write(self.repo, "clean.py", "x = 1\n")
        env = {"PATH": f"{Path(ast_grep_bin()).parent}:/usr/bin:/bin"}
        ev = cd.floor_evidence(self.repo, self.RULES, env)
        self.assertEqual(ev["floor.subprocess-needs-timeout"], ["jobs.py:2", "jobs.py:5"])
        self.assertEqual(ev["floor.subprocess-shell-true"], ["jobs.py:5"])
        self.assertEqual(ev["floor.cors-wildcard-credentials"], [])
        self.assertEqual(len(ev), 7)


class KitSuggestions(Base):
    def kits(self, root=".", **kw):
        return {k["kit"]: k for k in cd.kit_suggestions(self.repo, {"root": root, **kw})}

    def test_dart_add_and_keep(self):
        write(self.repo, "pubspec.yaml", DART_PUBSPEC)
        (k,) = self.kits().values()
        self.assertEqual((k["kit"], k["piece"], k["default"], k["layer"]), ("dart-analysis-options", "lint", "ADD", None))
        self.assertEqual(k["files"], [{"to": "analysis_options.yaml", "from": "kits/dart/analysis_options.yaml",
                                       "content": None}])
        self.assertTrue((COOK_ROOT / k["files"][0]["from"]).is_file())
        self.assertIn("dart pub add --dev lints", k["why"])
        write(self.repo, "analysis_options.yaml", "")
        k = self.kits()["dart-analysis-options"]
        self.assertEqual((k["default"], k["layer"], k["files"][0]["to"]),
                         ("KEEP", "include", ".cook/kits/dart/analysis_options.yaml"))

    def test_flutter_kit_uses_flutter_lints(self):
        write(self.repo, "app/pubspec.yaml", FLUTTER_PUBSPEC)
        k = self.kits("app")["dart-analysis-options"]
        content = k["files"][0]["content"]
        self.assertIn("include: package:flutter_lints/flutter.yaml\n", content)
        self.assertNotIn("\ninclude: package:lints/", content)
        self.assertIn("strict-casts: true", content)
        self.assertNotIn("dev_dependencies", k["why"])  # flutter_lints already there

    def test_swiftpm_kits(self):
        write(self.repo, "Package.swift", "// swift-tools-version: 6.0\nimport PackageDescription\n")
        ks = self.kits()
        self.assertEqual(list(ks), ["swiftlint", "swift-format", "swift-warnings-as-errors"])
        lint = ks["swiftlint"]
        block = cd.md_block(cd.SWIFT_TOOLING, "SwiftLint", "yaml")
        self.assertIn("opt_in_rules:", block)
        self.assertEqual((lint["default"], lint["files"]), ("ADD", [{"to": ".swiftlint.yml",
                                                                    "from": cd.SWIFT_TOOLING, "content": block}]))
        fmt = ks["swift-format"]
        if cd.md_block(cd.SWIFT_TOOLING, "swift-format") is None:
            self.assertEqual(fmt["default"], "REPORT")
            self.assertIn("dump-configuration", fmt["reportLine"])
        else:
            self.assertEqual(fmt["default"], "ADD")
        w = ks["swift-warnings-as-errors"]
        self.assertEqual((w["piece"], w["default"], w["files"]), ("types", "ASK", []))
        self.assertIn('.treatWarning("NoUseUnstructuredThrowingTask", as: .error),', w["lines"])
        self.assertIn("needs swift-tools-version 6.2; yours is 6.0", w["why"])

    def test_swift_keep_when_configured(self):
        write(self.repo, "Package.swift", "// swift-tools-version: 6.2\n.treatWarning(\"X\", as: .error)\n")
        write(self.repo, ".swiftlint.yml", "")
        write(self.repo, ".prettierrc", "{}")
        ks = self.kits()
        self.assertEqual((ks["swiftlint"]["default"], ks["swiftlint"]["layer"]), ("KEEP", "parent_config"))
        self.assertEqual(ks["swift-format"]["default"], "KEEP")
        self.assertIn("prettier", ks["swift-format"]["why"])
        self.assertEqual(ks["swift-warnings-as-errors"]["default"], "KEEP")

    def test_xcode_report_and_release_off(self):
        xcodeproj(self.repo, "App.xcodeproj")
        ks = self.kits()
        self.assertEqual(list(ks), ["swiftlint", "swift-format", "xcode-warnings-as-errors", "apple-release-check"])
        x = ks["xcode-warnings-as-errors"]
        self.assertEqual((x["default"], x["files"]), ("REPORT", []))
        self.assertIn("SWIFT_WARNINGS_AS_ERRORS_GROUPS = NoUseUnstructuredThrowingTask ExplicitSendable",
                      x["reportLine"])
        self.assertIn("never edits .pbxproj", x["reportLine"])
        r = ks["apple-release-check"]
        self.assertEqual((r["piece"], r["default"]), ("release", "OFF"))
        self.assertTrue((COOK_ROOT / r["files"][0]["from"]).is_file())
        write(self.repo, "App.xcodeproj/project.pbxproj", "SWIFT_TREAT_WARNINGS_AS_ERRORS = YES;\n")
        self.assertEqual(self.kits()["xcode-warnings-as-errors"]["default"], "KEEP")

    def test_other_kinds_have_no_kits(self):
        write(self.repo, "go.mod", "module x\n")
        self.assertEqual(cd.kit_suggestions(self.repo, {"root": ".", "kind": "go"}), [])
        write(self.repo, "a/build.gradle", "")
        self.assertEqual(cd.kit_suggestions(self.repo, {"root": "a"}), [])

    def test_md_block(self):
        self.assertIsNone(cd.md_block(cd.SWIFT_TOOLING, "No such heading"))
        self.assertIn(".treatWarning(", cd.md_block(cd.SWIFT_TOOLING, "Compiler settings", "swift"))


# ---------------------------------------------------------------- real tools (M4)


@unittest.skipUnless(shutil.which("dart"), "dart not on PATH")
class RealDart(Base):
    def test_dart_package(self):
        write(self.repo, "pubspec.yaml", DART_PUBSPEC)
        write(self.repo, "lib/a.dart", "int f() {\n  int x = \"s\";\n  var unused = 1;\n  return 1;\n}\n")
        write(self.repo, "lib/b.dart", "int g( ){return 2;}\n")
        write(self.repo, "test/a_test.dart", "void main() {}\n")
        git_commit(self.repo)
        self.assertEqual([(p["root"], p["kind"]) for p in cd.find_parts(self.repo)], [(".", "dart")])
        final = cd.prove(self.repo, cd.detect(self.repo, "."))
        self.assertEqual(final["commands"], {"lint": "dart analyze", "lintFile": "dart analyze {file}",
                                             "format": cd.DART_FORMAT, "test": "dart test"})
        self.assertEqual(final["proof"], {"lint": "findings", "lintFile": "findings", "format": "findings",
                                          "test": "not-run"})
        self.assertEqual(final["dropped"], [])
        if "lint" in final["issues"]:  # needs the hook's dart parser
            self.assertEqual(final["issues"]["lint"]["total"], 3)
            self.assertEqual(final["issues"]["lint"]["byRule"]["unused_local_variable"], 2)
        self.assertEqual((self.repo / "lib/b.dart").read_text(), "int g( ){return 2;}\n")  # never fixed
        self.assertValidCustom(final)
        r = cd.prove_other(self.repo, ".", "dart analyze lib/b.dart", "dart analyze {file}")
        self.assertEqual(r["proof"], {"lint": "passed", "lintFile": "findings"})


@unittest.skipUnless(shutil.which("swift") and shutil.which("swiftlint"), "swift / swiftlint not on PATH")
class RealSwift(Base):
    SRC = "public func f(_ x: Int?) -> Int {\n  let y: Int = x!\n    return y\n}\n"

    def test_swiftpm_package(self):
        write(self.repo, "Package.swift", "// swift-tools-version: 6.0\nimport PackageDescription\n"
                                          "let package = Package(name: \"Demo\", targets: [.target(name: \"Demo\")])\n")
        write(self.repo, "Sources/Demo/Demo.swift", self.SRC)
        write(self.repo, ".swiftlint.yml", "opt_in_rules: [force_unwrapping]\n")
        write(self.repo, ".swift-format", "{}\n")
        write(self.repo, ".gitignore", ".build/\n")
        git_commit(self.repo)
        final = cd.prove(self.repo, cd.detect(self.repo, "."), timeout=300)
        # lintFile is tried on the shallowest Swift file, Package.swift, which is clean.
        self.assertEqual(final["proof"], {"typecheck": "passed", "lint": "findings", "lintFile": "passed",
                                          "format": "findings"})
        self.assertEqual(final["issues"]["lint"], {"total": 3, "byRule": {"identifier_name": 2,
                                                                          "force_unwrapping": 1},
                                                   "source": "proof"})
        self.assertEqual(final["issues"]["typecheck"]["total"], 0)
        self.assertEqual(final["issues"]["format"]["total"], 1)
        self.assertEqual(final["leftovers"], [".build/"])  # SwiftPM's own build folder, reported only
        self.assertEqual((self.repo / "Sources/Demo/Demo.swift").read_text(), self.SRC)  # never fixed
        self.assertValidCustom(final)
        kits = {k["kit"]: k["default"] for k in cd.kit_suggestions(self.repo, cd.find_parts(self.repo)[0])}
        self.assertEqual(kits, {"swiftlint": "KEEP", "swift-format": "KEEP", "swift-warnings-as-errors": "ASK"})

    def test_xcode_app_layout_with_swiftlint(self):
        # The .xcodeproj is a stub folder: detection only reads it; xcodebuild is never run (M1).
        xcodeproj(self.repo, "ios/App.xcodeproj", scheme="App")
        write(self.repo, "ios/App/ContentView.swift", self.SRC)
        write(self.repo, "ios/.swiftlint.yml", "opt_in_rules: [force_unwrapping]\n")
        pkg(self.repo, "web/package.json", {"dependencies": {"react": "19"}})
        self.assertEqual([(p["root"], p["kind"]) for p in cd.find_parts(self.repo)],
                         [("ios", "swift"), ("web", "web")])
        m = cd.detect(self.repo, "ios")
        self.assertEqual(m["offered"][0]["command"], "xcodebuild build -quiet -project App.xcodeproj -scheme App")
        final = cd.prove(self.repo, m)
        self.assertEqual(final["proof"], {"lint": "findings", "lintFile": "findings"})
        self.assertNotIn("typecheck", final["commands"])
        self.assertEqual(final["issues"]["lint"]["total"], 3)
        self.assertEqual(final["offered"], m["offered"])
        self.assertValidCustom(final)


class Cli(Base):
    def test_cli_parts(self):
        pkg(self.repo, "a/package.json", {})
        out = subprocess.run([sys.executable, str(COOK_ROOT / "scripts" / "cook_detect.py"), "parts",
                              "--project", str(self.repo)], capture_output=True, text=True)
        self.assertEqual(out.returncode, 0)
        self.assertEqual(json.loads(out.stdout)[0]["root"], "a")

    def test_cli_harness_and_kits(self):
        write(self.repo, "pubspec.yaml", DART_PUBSPEC)
        for mode, check in (("harness", lambda d: d["formatter"]["tool"] is None),
                            ("kits", lambda d: d[0]["kit"] == "dart-analysis-options")):
            out = subprocess.run([sys.executable, str(COOK_ROOT / "scripts" / "cook_detect.py"), mode,
                                  "--project", str(self.repo)], capture_output=True, text=True)
            self.assertEqual(out.returncode, 0, out.stderr)
            self.assertTrue(check(json.loads(out.stdout)), mode)


if __name__ == "__main__":
    unittest.main(verbosity=1)
