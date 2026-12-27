#!/usr/bin/env python3
"""Tests for scripts/cook_stack.py (v1.7.0 Phase 1; v1.8.0 parts). Dev tool, stdlib only.

    python3 tests/test_cook_stack.py
    COOK_NET_TESTS=1 python3 tests/test_cook_stack.py   # + one real npm install

Every test builds a throwaway git project in a temp folder with a committed
baseline. The core gate: `setup --apply` then `remove --apply` leaves
`git status --porcelain` empty, and the dry run lists exactly the paths apply
changes. Layered mode runs against a stub cook_layer, so these tests do not
depend on Phase 3's rules.
"""
from __future__ import annotations

import contextlib
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
import tomllib
import time
import unittest
from pathlib import Path

COOK_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(COOK_ROOT / "scripts"))

import cook_stack  # noqa: E402

MARK = "cook_hook.py"


def git(cwd: Path, *args: str) -> str:
    return subprocess.run(["git", *args], cwd=cwd, capture_output=True, text=True, check=True).stdout


def porcelain(cwd: Path) -> list[str]:
    return [ln for ln in git(cwd, "status", "--porcelain", "-uall").splitlines() if ln]


def changed_paths(cwd: Path) -> set[str]:
    return {ln[3:] for ln in porcelain(cwd)}


def run(root: Path, *argv: str) -> tuple[int, str]:
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf), contextlib.redirect_stderr(io.StringIO()):
        code = cook_stack.main([*argv, "--project", str(root)])
    return code, buf.getvalue()


def run_json(root: Path, *argv: str) -> tuple[int, dict]:
    code, out = run(root, *argv, "--json")
    return code, json.loads(out)


class StubLayer:
    """Contract-shaped stand-in for cook_layer: layers tsconfig.json with one line."""

    LINE = '  "extends": "./.cook/web/tsconfig.json",\n'

    @staticmethod
    def plan(project_root, stack_dir, manifest):
        actions = []
        if (project_root / "tsconfig.json").exists():
            actions.append({"path": "tsconfig.json", "action": "layered",
                            "inserted": StubLayer.LINE, "reason": "extend cook's base"})
            actions.append({"path": ".cook/web/tsconfig.json", "action": "created",
                            "content": '{ "compilerOptions": { "strict": true } }\n',
                            "reason": "cook base"})
        mode = "layered" if actions else "fresh"
        cmds = dict(manifest["commands"])
        return {"mode": mode, "actions": actions, "commands": cmds,
                "lint_skipped": False, "report": ["stub: tsconfig is looser than cook"] if actions else []}

    @staticmethod
    def apply(project_root, plan):
        out = []
        for a in plan["actions"]:
            p = project_root / a["path"]
            if a["action"] == "layered":
                text = p.read_text()
                p.write_text(text.replace("{\n", "{\n" + a["inserted"], 1))
                out.append({"path": a["path"], "action": "layered", "sha256After": None,
                            "backup": None, "inserted": a["inserted"]})
            else:
                p.parent.mkdir(parents=True, exist_ok=True)
                p.write_text(a["content"])
                out.append({"path": a["path"], "action": "created", "sha256After": None, "backup": None})
        return out

    @staticmethod
    def revert(project_root, change):
        p = project_root / change["path"]
        text = p.read_text()
        if change.get("inserted") and change["inserted"] in text:
            p.write_text(text.replace(change["inserted"], "", 1))
            return None
        return "edited since setup; left it"


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="cook-stack-test-"))
        self.root = self.tmp / "proj"
        self.root.mkdir()
        self._orig_layer = cook_stack.load_layer
        cook_stack.load_layer = lambda: StubLayer
        self._orig_uv = cook_stack.uv_version
        cook_stack.uv_version = lambda: "0.13.17"  # the stack wants >=0.13; system uv may be older

    def tearDown(self):
        cook_stack.load_layer = self._orig_layer
        cook_stack.uv_version = self._orig_uv
        shutil.rmtree(self.tmp, ignore_errors=True)

    def write(self, rel: str, text: str) -> None:
        p = self.root / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text)

    def commit(self) -> None:
        git(self.root, "init", "-q")
        git(self.root, "-c", "user.email=t@t", "-c", "user.name=t", "add", "-A")
        git(self.root, "-c", "user.email=t@t", "-c", "user.name=t", "commit", "-qm", "base", "--allow-empty")

    def web_project(self, lockfile="package-lock.json", deps=("react",)):
        pkg = {"name": "app", "private": True, "dependencies": {d: "^1.0.0" for d in deps}}
        self.write("package.json", json.dumps(pkg, indent=2) + "\n")
        if lockfile:
            self.write(lockfile, "{}\n")
        self.write("src/a.ts", "export const a = 1;\n")

    def gate(self, *setup_args: str) -> dict:
        """dry-run paths == applied paths; remove leaves the tree clean."""
        self.commit()
        code, plan = run_json(self.root, "setup", "--no-install", *setup_args)
        self.assertEqual(code, 0, plan)
        self.assertEqual(porcelain(self.root), [], "dry run must not write")
        code, _ = run(self.root, "setup", "--no-install", "--apply", *setup_args)
        self.assertEqual(code, 0)
        self.assertEqual(changed_paths(self.root), set(plan["paths"]))
        lock = json.loads((self.root / ".cook/stack.lock.json").read_text())
        code, _ = run(self.root, "remove", "--apply")
        self.assertEqual(code, 0)
        self.assertEqual(porcelain(self.root), [])
        self.assertFalse((self.root / ".cook").exists())
        return lock


class TestGate(Base):
    def test_fresh_web_gate_and_lock_schema(self):
        self.web_project()
        self.write(".gitignore", "dist/")  # no trailing newline
        lock = self.gate()
        self.assertEqual(set(lock), {"lockVersion", "cookVersion", "createdAt", "parts", "changes", "packagesAdded",
                                     "createdDirs", "install"})
        self.assertEqual(lock["lockVersion"], 2)
        self.assertEqual(lock["install"]["status"], "skipped")
        part = lock["parts"][0]
        v1 = {"root", "stack", "stackVersion", "source", "mode", "packageManager",
              "commands", "lintSkipped", "protectedFiles", "fileGlobs"}
        v2 = {"kind", "setupMode", "start", "pieces", "off", "origin", "guardFiles", "issues", "overrides"}
        self.assertEqual(set(part), v1 | v2)
        self.assertEqual((part["setupMode"], part["start"], part["off"], part["overrides"]),
                         ("recommended", "web", [], []))
        self.assertTrue(all(v["choice"] in ("ADD", "KEEP") for v in part["pieces"].values()), part["pieces"])
        self.assertEqual((part["stack"], part["mode"], part["packageManager"], part["source"]),
                         ("web", "fresh", "npm", "cook"))
        self.assertIn("floorFile", part["commands"])
        for c in lock["changes"]:
            self.assertLessEqual({"path", "action", "sha256After", "backup"}, set(c))
            self.assertIn(c["action"], {"created", "layered", "appended", "installed", "hooks"})
        app = next(c for c in lock["changes"] if c["path"] == ".gitignore")
        self.assertEqual(app["action"], "appended")
        self.assertTrue(app["inserted"].startswith("\nnode_modules/"))
        self.assertEqual(app["backup"], ".cook/backup/.gitignore")
        self.assertTrue(any(c["path"].startswith(".cook/web/floor/rules/") for c in lock["changes"]))

    def test_fresh_python_gate(self):
        self.write("main.py", "print('hi')\n")
        lock = self.gate()
        part = lock["parts"][0]
        self.assertEqual((part["stack"], part["packageManager"]), ("python", "uv"))
        self.assertIn("pyproject.toml", {c["path"] for c in lock["changes"]})

    def test_existing_settings_preserved_and_restored(self):
        self.web_project()
        other = {"permissions": {"allow": ["Bash(ls)"]},
                 "hooks": {"PreToolUse": [{"matcher": "Bash", "hooks": [{"type": "command", "command": "echo hi"}]}]}}
        self.write(".claude/settings.json", json.dumps(other, indent=4) + "\n")
        self.commit()
        run(self.root, "setup", "--no-install", "--apply")
        s = json.loads((self.root / ".claude/settings.json").read_text())
        self.assertEqual(s["permissions"], other["permissions"])
        self.assertEqual(len(s["hooks"]["PreToolUse"]), 2)
        self.assertEqual(s["hooks"]["PreToolUse"][0], other["hooks"]["PreToolUse"][0])
        self.assertIn("Stop", s["hooks"])
        run(self.root, "remove", "--apply")
        self.assertEqual(porcelain(self.root), [])  # byte-identical restore (indent 4 kept)

    def test_layered_gate_with_stub(self):
        self.web_project()
        self.write("tsconfig.json", '{\n  "compilerOptions": {}\n}\n')
        lock = self.gate()
        self.assertEqual(lock["parts"][0]["mode"], "layered")
        layered = next(c for c in lock["changes"] if c["path"] == "tsconfig.json")
        self.assertEqual(layered["backup"], ".cook/backup/tsconfig.json")
        self.assertIsNotNone(layered["sha256After"])

    def test_python_existing_pyproject_uses_uv_add(self):
        self.write("pyproject.toml", '[project]\nname = "x"\nversion = "0.1.0"\n'
                                     '[dependency-groups]\ndev = ["ruff>=0.1"]\n')
        code, plan = run_json(self.root, "setup")
        self.assertEqual(code, 0)
        cmd = plan["install"][0]["cmd"]
        self.assertEqual(cmd[:3], ["uv", "add", "--dev"])
        self.assertFalse(any(c.startswith("ruff") for c in cmd[3:]), "project's ruff is kept")
        self.assertTrue(any(c.startswith("ty") for c in cmd[3:]))
        self.assertIn("pyproject.toml", plan["install"][0]["touches"])


class TestEdits(Base):
    def test_edited_file_left_with_warning(self):
        self.web_project()
        self.commit()
        run(self.root, "setup", "--no-install", "--apply")
        with (self.root / "eslint.config.js").open("a") as fh:
            fh.write("// mine\n")
        code, st = run_json(self.root, "status")
        self.assertEqual(st["edited"], ["eslint.config.js"])
        code, out = run_json(self.root, "remove", "--apply")
        self.assertTrue(any("eslint.config.js" in w for w in out["warnings"]))
        self.assertEqual(changed_paths(self.root), {"eslint.config.js"})

    def test_edited_settings_strips_only_cook_hooks(self):
        self.web_project()
        self.commit()
        run(self.root, "setup", "--no-install", "--apply")
        p = self.root / ".claude/settings.json"
        s = json.loads(p.read_text())
        s["permissions"] = {"allow": ["Bash(npm test)"]}
        p.write_text(json.dumps(s))
        run(self.root, "remove", "--apply")
        left = json.loads(p.read_text())
        self.assertEqual(left, {"permissions": {"allow": ["Bash(npm test)"]}})
        self.assertNotIn(MARK, p.read_text())

    def test_hooks_never_duplicated(self):
        entries = cook_stack.hook_entries()
        self.web_project()
        self.write(".claude/settings.json", json.dumps({"hooks": entries}) + "\n")
        code, plan = run_json(self.root, "setup")
        self.assertFalse(any(op["kind"] == "hooks" for op in plan["ops"]))

    def test_other_lint_hook_asks_before_post_edit(self):
        """v1.9.0: the user's own lint-on-edit hook makes hook.post an ASK row;
        unanswered, cook's after-edit check stays off for the part (lock `off`).
        PostToolUse is still installed: it marks the part edited for Stop."""
        self.web_project()
        other = {"hooks": {"PostToolUse": [{"matcher": "Edit|Write",
                                            "hooks": [{"type": "command", "command": "npx eslint --fix"}]}]}}
        self.write(".claude/settings.json", json.dumps(other))
        self.commit()
        code, plan = run_json(self.root, "setup")
        row = next(r for r in plan["rows"]["parts"][0]["rows"] if r["piece"] == "hook.post")
        self.assertEqual(row["choice"], "ASK")
        hooks = next(op for op in plan["ops"] if op["kind"] == "hooks")
        self.assertEqual(hooks["events"], ["PreToolUse", "PostToolUse", "Stop"])
        run(self.root, "setup", "--no-install", "--apply")
        part = json.loads((self.root / ".cook/stack.lock.json").read_text())["parts"][0]
        self.assertIn("hook.post", part["off"])
        self.assertEqual(part["pieces"]["hook.post"]["choice"], "ASK")
        run(self.root, "remove", "--apply")
        shutil.rmtree(self.root / ".cook", ignore_errors=True)
        code, plan = run_json(self.root, "setup", "--use-cook", "hook.post")
        row = next(r for r in plan["rows"]["parts"][0]["rows"] if r["piece"] == "hook.post")
        self.assertEqual(row["choice"], "ADD")


class TestDecisions(Base):
    def test_empty_dir_lists_stacks(self):
        code, out = run(self.root, "setup")
        self.assertEqual(code, 2)
        self.assertIn("--stack", out)
        self.assertIn("web", out)
        self.assertIn("python", out)

    def test_ambiguous(self):
        self.web_project()
        self.write("pyproject.toml", '[project]\nname="x"\n')
        code, out = run(self.root, "setup")
        self.assertEqual(code, 2)
        self.assertIn("--stack python|web", out.replace("web|python", "python|web"))

    def test_no_lockfile_asks_for_pm(self):
        self.web_project(lockfile=None)
        code, out = run(self.root, "setup")
        self.assertEqual(code, 2)
        self.assertIn("--pm", out)
        code, plan = run_json(self.root, "setup", "--pm", "pnpm")
        self.assertEqual(plan["install"][0]["cmd"][:3], ["pnpm", "add", "-D"])

    def test_pm_from_lockfile(self):
        want = {"package-lock.json": ["npm", "install", "-D"], "pnpm-lock.yaml": ["pnpm", "add", "-D"],
                "yarn.lock": ["yarn", "add", "-D"], "bun.lock": ["bun", "add", "-d"]}
        for lockfile, cmd in want.items():
            with self.subTest(lockfile=lockfile):
                for f in want:
                    (self.root / f).unlink(missing_ok=True)
                self.web_project(lockfile=lockfile)
                code, plan = run_json(self.root, "setup")
                self.assertEqual(plan["install"][0]["cmd"][:len(cmd)], cmd)
                self.assertIn(lockfile, plan["install"][0]["touches"])

    def test_two_lockfiles_is_a_decision(self):
        self.web_project()
        self.write("yarn.lock", "")
        code, out = run(self.root, "setup")
        self.assertEqual(code, 2)
        self.assertIn("--pm npm|yarn", out)

    def test_existing_dev_dependency_kept(self):
        self.web_project(deps=("react",))
        pkg = json.loads((self.root / "package.json").read_text())
        pkg["devDependencies"] = {"vitest": "^4.0.0"}
        self.write("package.json", json.dumps(pkg))
        code, plan = run_json(self.root, "setup")
        self.assertFalse(any(p.startswith("vitest@") for p in plan["packages"]))
        self.assertTrue(any("vitest@^4.0.0" in r for r in plan["report"]))

    def test_already_set_up(self):
        self.web_project()
        self.commit()
        run(self.root, "setup", "--no-install", "--apply")
        code, out = run(self.root, "setup")
        self.assertEqual(code, 0)
        self.assertIn("already set up", out)

    def test_heph_project_untouched(self):
        for marker in ("heph.config.json", ".heph/results.json"):
            with self.subTest(marker=marker):
                shutil.rmtree(self.root)
                self.root.mkdir()
                self.web_project()
                self.write(marker, "{}\n")
                self.commit()
                code, out = run(self.root, "setup", "--apply", "--no-install")
                self.assertEqual(code, 0)
                self.assertIn("Heph", out)
                self.assertEqual(porcelain(self.root), [])


class TestUpdate(Base):
    def test_status_and_update(self):
        self.web_project()
        self.commit()
        run(self.root, "setup", "--no-install", "--apply")
        lockp = self.root / ".cook/stack.lock.json"
        lock = json.loads(lockp.read_text())
        self.assertTrue(run_json(self.root, "status")[1]["parts"][0]["upToDate"])
        # Pretend an older stack was applied: different version, old eslint config.
        lock["parts"][0]["stackVersion"] = "0.1.0"
        lockp.write_text(json.dumps(lock))
        st = run_json(self.root, "status")[1]
        self.assertFalse(st["parts"][0]["upToDate"])
        before = {p: (self.root / p).read_bytes() for p in ("eslint.config.js", ".gitignore", ".cook/stack.lock.json")}
        code, out = run(self.root, "update")
        self.assertEqual(code, 0)
        cur = json.loads((COOK_ROOT / "stacks/web/stack.json").read_text())["version"]
        self.assertIn(f"0.1.0 -> {cur}", out)
        self.assertIn(f'"stackVersion": "{cur}"', out)
        self.assertEqual({p: (self.root / p).read_bytes() for p in before}, before, "dry run wrote")
        code, out = run(self.root, "update", "--apply", "--no-install")
        self.assertEqual(code, 0, out)
        self.assertEqual(json.loads(lockp.read_text())["parts"][0]["stackVersion"], cur)
        s = json.loads((self.root / ".claude/settings.json").read_text())
        self.assertEqual(len(s["hooks"]["PreToolUse"]), 1)
        run(self.root, "remove", "--apply")
        self.assertEqual(porcelain(self.root), [])

    def test_update_current_is_noop(self):
        self.web_project()
        self.commit()
        run(self.root, "setup", "--no-install", "--apply")
        code, out = run(self.root, "update", "--apply")
        self.assertEqual(code, 0)
        self.assertIn("current", out)


class TestPreReleaseFixes(Base):
    """P1, P3, P4, F2, F4, F5 (v1.7.0 proof follow-ups)."""

    def py_pyproject(self, plan_lines: str) -> str:
        return plan_lines

    def test_p1_src_package_keeps_packaging_on(self):
        self.write("src/inventory/__init__.py", "")
        self.write("src/inventory/core.py", "X = 1\n")
        code, out = run(self.root, "setup", "--stack", "python", "--no-install")
        self.assertEqual(code, 0, out)
        self.assertIn("Python layout: src package (src/inventory/) -> packaging on", out)
        code, plan = run_json(self.root, "setup", "--stack", "python", "--no-install")
        self.assertEqual(plan["pythonLayout"], {"layout": "src", "package": "inventory", "packaging": True})
        lock = self.gate("--stack", "python")
        self.assertIn("pyproject.toml", {c["path"] for c in lock["changes"]})
        # Apply writes the packaged variant.
        run(self.root, "setup", "--stack", "python", "--no-install", "--apply")
        import tomllib
        data = tomllib.loads((self.root / "pyproject.toml").read_text())
        self.assertEqual(data["build-system"]["build-backend"], "uv_build")
        self.assertEqual(data["project"]["name"], "inventory")
        self.assertNotIn("package", data["tool"]["uv"])

    def test_p1_flat_scripts_packaging_off(self):
        self.write("main.py", "print('hi')\n")
        code, out = run(self.root, "setup", "--no-install")
        self.assertIn("Python layout: flat scripts -> packaging off", out)
        self.commit()
        run(self.root, "setup", "--no-install", "--apply")
        import tomllib
        data = tomllib.loads((self.root / "pyproject.toml").read_text())
        self.assertNotIn("build-system", data)
        self.assertIs(data["tool"]["uv"]["package"], False)
        self.assertEqual((self.root / "pyproject.toml").read_bytes(),
                         (cook_stack.STACKS / "python/pyproject.toml").read_bytes())

    def test_p1_two_src_packages_packaging_off(self):
        self.write("src/a/__init__.py", "")
        self.write("src/b/__init__.py", "")
        code, out = run(self.root, "setup", "--stack", "python", "--no-install")
        self.assertIn("2 src packages (a, b) -> packaging off", out)

    def test_p3_project_lint_config_protected(self):
        self.web_project()
        for f in (".oxlintrc.json", "biome.json", ".prettierrc", ".eslintrc.json"):
            self.write(f, "{}\n")
        code, out = run(self.root, "setup", "--no-install")
        self.assertIn("Protect (the project's own lint config", out)
        lock = self.gate()
        prot = lock["parts"][0]["protectedFiles"]
        for f in (".oxlintrc.json", "biome.json", ".prettierrc", ".eslintrc.json"):
            self.assertIn(f, prot)
        self.assertIn("eslint.config.*", prot)  # the stack's own list stays

    def test_p3_python_lint_configs(self):
        self.write("pyproject.toml", '[project]\nname = "x"\nversion = "0.1.0"\n')
        self.write(".flake8", "[flake8]\nmax-line-length = 120\n")
        self.write(".pylintrc", "[MAIN]\n")
        self.write("setup.cfg", "[metadata]\nname = x\n[isort]\nprofile = black\n")
        self.write("tox.ini", "[tox]\nenvlist = py314\n")  # no lint section: not listed
        code, plan = run_json(self.root, "setup", "--no-install")
        self.assertEqual(plan["protectProjectLintConfig"], [".flake8", ".pylintrc", "setup.cfg"])

    def test_p4_typescript_swap_listed_when_eslint_installed(self):
        self.web_project()
        pkg = json.loads((self.root / "package.json").read_text())
        pkg["devDependencies"] = {"typescript": "~7.0.2"}
        self.write("package.json", json.dumps(pkg))
        # v1.9.0: swapping the user's typescript asks first; unanswered, theirs stays.
        code, plan = run_json(self.root, "setup")
        row = next(r for r in plan["rows"]["parts"][0]["rows"] if r["piece"] == "packages.swap")
        self.assertEqual(row["choice"], "ASK")
        self.assertFalse(any(p.startswith("typescript@") for p in plan["packages"]))
        self.assertEqual(plan["swaps"], [])
        self.assertTrue(any("kept your typescript" in r for r in plan["report"]))
        code, out = run(self.root, "setup", "--use-cook", "packages.swap")
        self.assertIn("Package swap: typescript: ~7.0.2 -> TS 6 compatibility alias for ESLint", out)
        self.assertIn("tsc still runs TS 7 via @typescript/native", out)
        code, plan = run_json(self.root, "setup", "--use-cook", "packages.swap")
        self.assertTrue(any(p.startswith("typescript@npm:@typescript/typescript6") for p in plan["packages"]))

    def test_p4_no_swap_when_lint_skipped(self):
        self.web_project()
        pkg = json.loads((self.root / "package.json").read_text())
        pkg["devDependencies"] = {"typescript": "~7.0.2", "@biomejs/biome": "^2.0.0"}
        self.write("package.json", json.dumps(pkg))
        self.write("biome.json", "{}\n")
        cook_stack.load_layer = self._orig_layer
        code, plan = run_json(self.root, "setup")
        self.assertTrue(plan["lintSkipped"])
        self.assertEqual(plan["swaps"], [])
        self.assertFalse(any(spec.startswith("typescript@") for spec in plan["packages"]))

    def test_spec_names(self):
        self.assertEqual(cook_stack.spec_name("typescript@npm:@typescript/typescript6@^6.0.2", False), "typescript")
        self.assertEqual(cook_stack.spec_name("@typescript/native@npm:typescript@~7.0.2", False), "@typescript/native")
        self.assertEqual(cook_stack.spec_name("@ast-grep/cli@~0.51.4", False), "@ast-grep/cli")
        self.assertEqual(cook_stack.spec_name("vite@^8", False), "vite")

    def test_f2_reinstall_command_after_restoring_lockfile(self):
        for lockfile, want in (("package-lock.json", "npm ci"), ("pnpm-lock.yaml", "pnpm install --frozen-lockfile")):
            with self.subTest(lockfile=lockfile):
                shutil.rmtree(self.root)
                self.root.mkdir()
                self.web_project(lockfile=lockfile)
                self.commit()
                code, out = run(self.root, "setup", "--no-install", "--apply")
                lockp = self.root / ".cook/stack.lock.json"
                lock = json.loads(lockp.read_text())
                # What a real install records: the lockfile changed, with a backup.
                (self.root / ".cook/backup").mkdir(parents=True, exist_ok=True)
                shutil.copy2(self.root / lockfile, self.root / ".cook/backup" / lockfile)
                (self.root / lockfile).write_text('{"changed": true}\n')
                lock["changes"].append({"path": lockfile, "action": "installed", "backup": f".cook/backup/{lockfile}",
                                        "sha256After": cook_stack.sha256(self.root / lockfile)})
                lockp.write_text(json.dumps(lock))
                code, out = run(self.root, "remove")
                self.assertIn(f"Next: run `{want}`", out)
                self.assertTrue((self.root / ".cook").exists(), "dry run wrote")
                code, out = run(self.root, "remove", "--apply")
                self.assertIn(f"Next: run `{want}`", out)
                self.assertIn("cook does not run it", out)
                self.assertEqual(porcelain(self.root), [])

    def test_f4_pycache_in_created_dirs_removed_elsewhere_kept(self):
        self.write("main.py", "print('hi')\n")
        self.write("lib/x.py", "X = 1\n")
        self.commit()
        run(self.root, "setup", "--no-install", "--apply")
        lock = json.loads((self.root / ".cook/stack.lock.json").read_text())
        self.assertIn("tests", lock["createdDirs"])
        self.assertNotIn("lib", lock["createdDirs"])
        for d in ("tests/__pycache__", ".claude/skills/cook-python/refs/__pycache__", "lib/__pycache__", "__pycache__"):
            self.write(f"{d}/m.cpython-314.pyc", "x")
        run(self.root, "remove", "--apply")
        self.assertFalse((self.root / "tests").exists())
        self.assertTrue((self.root / "lib/__pycache__/m.cpython-314.pyc").exists())
        self.assertTrue((self.root / "__pycache__/m.cpython-314.pyc").exists())
        shutil.rmtree(self.root / "lib/__pycache__")
        shutil.rmtree(self.root / "__pycache__")
        self.assertEqual(porcelain(self.root), [])

    def test_f4_created_dir_with_user_files_kept(self):
        self.write("main.py", "print('hi')\n")
        self.commit()
        run(self.root, "setup", "--no-install", "--apply")
        self.write("tests/test_mine.py", "def test_x(): pass\n")
        self.write("tests/__pycache__/test_mine.pyc", "x")
        run(self.root, "remove", "--apply")
        self.assertTrue((self.root / "tests/test_mine.py").exists())
        self.assertFalse((self.root / "tests/__pycache__").exists())
        self.assertFalse((self.root / "tests/conftest.py").exists())

    def test_f5_old_uv_blocks_before_writing(self):
        self.write("main.py", "print('hi')\n")
        self.commit()
        cook_stack.uv_version = lambda: "0.11.31"
        code, out = run(self.root, "setup")
        self.assertEqual(code, 2)
        self.assertIn("Blocker: uv 0.11.31 is older than this stack needs (>=0.13)", out)
        self.assertIn("uv self update", out)
        self.assertIn("Install:", out, "the dry run still shows the plan")
        code, out = run(self.root, "setup", "--apply")
        self.assertEqual(code, 2)
        self.assertEqual(porcelain(self.root), [])
        cook_stack.uv_version = lambda: None
        code, out = run(self.root, "setup", "--apply")
        self.assertEqual(code, 2)
        self.assertIn("uv is not installed", out)
        self.assertEqual(porcelain(self.root), [])

    def test_f5_web_stack_needs_no_uv(self):
        self.web_project()
        cook_stack.uv_version = lambda: None
        code, plan = run_json(self.root, "setup")
        self.assertEqual((code, plan["blockers"]), (0, []))

    def test_version_ok(self):
        self.assertTrue(cook_stack.version_ok("0.13.17", ">=0.13"))
        self.assertTrue(cook_stack.version_ok("0.13", ">=0.13"))
        self.assertFalse(cook_stack.version_ok("0.11.31", ">=0.13"))
        self.assertFalse(cook_stack.version_ok("1.0.0", ">=0.13,<1"))

    def test_f5_status_reports_failed_install(self):
        self.write("main.py", "print('hi')\n")
        self.commit()
        run(self.root, "setup", "--no-install", "--apply")
        code, out = run(self.root, "status")
        self.assertIn("Install was skipped at setup", out)
        lockp = self.root / ".cook/stack.lock.json"
        lock = json.loads(lockp.read_text())
        lock["install"] = {"status": "failed", "commands": ["uv sync"],
                           "error": "error: Required uv version `>=0.13` does not match the running version `0.11.31`"}
        lockp.write_text(json.dumps(lock))
        code, out = run(self.root, "status")
        self.assertIn("Install failed at setup (`uv sync`): error: Required uv version", out)
        self.assertEqual(run_json(self.root, "status")[1]["install"]["status"], "failed")

    def test_f5_install_failure_recorded(self):
        self.write("main.py", "print('hi')\n")
        self.commit()
        orig = cook_stack.run_install
        cook_stack.run_install = lambda plan: (False, 0.1, "boom")
        try:
            code, out = run(self.root, "setup", "--apply")
        finally:
            cook_stack.run_install = orig
        self.assertEqual(code, 1)
        lock = json.loads((self.root / ".cook/stack.lock.json").read_text())
        self.assertEqual(lock["install"], {"status": "failed", "commands": ["uv sync"], "error": "boom"})


@unittest.skipIf(cook_stack.load_layer() is None, "scripts/cook_layer.py not present")
class TestRealLayer(Base):
    """The same gate against Phase 3's real cook_layer."""

    def setUp(self):
        super().setUp()
        cook_stack.load_layer = self._orig_layer

    def test_fresh_web(self):
        self.web_project()
        self.assertEqual(self.gate()["parts"][0]["mode"], "fresh")

    def test_layered_web(self):
        self.web_project()
        self.write("tsconfig.json", '{\n  // mine\n  "compilerOptions": { "strict": false }\n}\n')
        self.write("eslint.config.js", "export default [\n  { rules: {} },\n];\n")
        lock = self.gate()
        self.assertEqual(lock["parts"][0]["mode"], "layered")
        acts = {c["path"]: c["action"] for c in lock["changes"]}
        self.assertEqual(acts.get("tsconfig.json"), "layered")
        self.assertEqual(acts.get("eslint.config.js"), "layered")

    def test_layered_never_copies_skip_files(self):
        """vitest.config.ts would shadow the project's vite.config.ts (plugins, aliases)."""
        self.web_project()
        self.write("tsconfig.json", '{\n  "compilerOptions": {}\n}\n')
        self.write("vite.config.ts", "export default { plugins: [] };\n")
        code, plan = run_json(self.root, "setup")
        self.assertEqual(plan["mode"], "layered")
        skip = set(cook_stack.load_layer().plan(self.root, cook_stack.STACKS / "web",
                                                cook_stack.load_stacks()["web"][1]).skip_files)
        self.assertIn("vitest.config.ts", skip)
        copied = {op["path"] for op in plan["ops"] if op["kind"] == "create"}
        self.assertFalse(skip & copied, copied)
        self.assertNotIn("vitest.config.ts", plan["paths"])
        # python: conftest.py, sgconfig.yml and .ast-grep/** stay out too
        shutil.rmtree(self.root)
        self.root.mkdir()
        self.write("pyproject.toml", '[project]\nname = "x"\nversion = "0.1.0"\n')
        code, plan = run_json(self.root, "setup")
        self.assertEqual(plan["mode"], "layered")
        copied = [op["path"] for op in plan["ops"] if op["kind"] == "create"]
        bad = [p for p in copied if p in ("tests/conftest.py", "sgconfig.yml") or p.startswith(".ast-grep/")]
        self.assertEqual(bad, [])

    def test_layered_web_other_linter(self):
        self.web_project()
        pkg = json.loads((self.root / "package.json").read_text())
        pkg["devDependencies"] = {"@biomejs/biome": "^2.0.0"}
        self.write("package.json", json.dumps(pkg))
        self.write("biome.json", "{}\n")
        code, plan = run_json(self.root, "setup")
        self.assertTrue(plan["lintSkipped"])
        self.assertFalse(any("eslint" in p for p in plan["packages"]))
        self.assertTrue(any(p.startswith("@ast-grep/cli") for p in plan["packages"]))

    def test_layered_python(self):
        self.write("pyproject.toml", '[project]\nname = "x"\nversion = "0.1.0"\n\n[tool.ruff]\nline-length = 100\n')
        self.write("app.py", "print('hi')\n")
        lock = self.gate()
        self.assertEqual(lock["parts"][0]["mode"], "layered")
        self.assertIn("pyproject.toml", {c["path"] for c in lock["changes"]})


# --------------------------------------------------------------------------
# v1.8.0: parts and custom stacks


class StubDetect:
    """Contract-shaped stand-in for cook_detect (Agent A): finds parts by marker
    files, detects Go and package.json-script checks, proves them by running."""

    MARKERS = ("package.json", "go.mod", "pyproject.toml", "pubspec.yaml")

    @staticmethod
    def find_parts(repo):
        def markers(d):
            return [m for m in StubDetect.MARKERS if (d / m).is_file()]
        out = []
        dirs = [d for d in sorted(repo.iterdir()) if d.is_dir() and not d.name.startswith(".")
                and d.name not in ("node_modules", "dist", "build", "vendor")]
        for d in dirs:
            if d.name in ("apps", "packages", "services"):
                dirs += [x for x in sorted(d.iterdir()) if x.is_dir()]
        for d in dirs:
            if markers(d):
                out.append({"root": d.relative_to(repo).as_posix(), "markers": markers(d), "workspaceRoot": False})
        root_m = markers(repo)
        pkg = json.loads((repo / "package.json").read_text()) if (repo / "package.json").is_file() else {}
        ws = bool(pkg.get("workspaces")) or (repo / "pnpm-workspace.yaml").exists()
        if root_m and not (ws and out):
            out.insert(0, {"root": ".", "markers": root_m, "workspaceRoot": ws})
        return out or [{"root": ".", "markers": [], "workspaceRoot": False}]

    @staticmethod
    def detect(repo, part_root):
        d = repo / part_root
        cand, frm, lang, globs = {}, [], "unknown", []
        if (d / "go.mod").is_file():
            lang, globs, frm = "go", ["**/*.go"], ["go.mod"]
            cand = {"typecheck": [GO_BUILD], "lint": ["golangci-lint run", "go vet ./..."],
                    "lintFile": ["gofmt -l {file}"], "test": ["go test ./..."]}
        elif (d / "package.json").is_file():
            scripts = json.loads((d / "package.json").read_text()).get("scripts") or {}
            lang, globs, frm = "javascript", ["**/*.js", "**/*.ts", "**/*.tsx"], ["package.json"]
            for slot in ("lint", "typecheck", "test"):
                if slot in scripts:
                    cand[slot] = [f"npm run {slot}"]
                    frm.append(f"package.json:{slot}")
        slug = "root" if part_root == "." else part_root.replace("/", "-")
        return {"name": f"custom-{slug}", "version": "1", "source": "custom", "partRoot": part_root,
                "language": lang, "detectedFrom": frm, "commands": {}, "fileGlobs": globs,
                "protectedFiles": [".golangci.yml"] if lang == "go" else [], "candidates": cand}

    @staticmethod
    def prove(repo, manifest, timeout=120):
        d = repo / manifest["partRoot"]
        m = {k: v for k, v in manifest.items() if k != "candidates"}
        m["commands"], m["proof"], m["dropped"] = {}, {}, []
        for slot, cmds in manifest["candidates"].items():
            for cmd in cmds:
                if slot == "test":
                    m["commands"][slot], m["proof"][slot] = cmd, "not-run"
                    break
                run_cmd = cmd
                if "{file}" in cmd:
                    files = [f for f in sorted(d.rglob("*.go"))]
                    if not files:
                        m["dropped"].append({"slot": slot, "command": cmd, "reason": "no file to try it on"})
                        continue
                    run_cmd = cmd.replace("{file}", files[0].relative_to(d).as_posix())
                r = subprocess.run(run_cmd, shell=True, cwd=d, capture_output=True, text=True)
                if r.returncode in (126, 127) or "Missing script" in r.stderr:
                    m["dropped"].append({"slot": slot, "command": cmd, "reason": f"exit {r.returncode}: command not found"})
                    continue
                m["commands"][slot] = cmd
                m["proof"][slot] = "passed" if r.returncode == 0 else "findings"
                break
        if not any(k in m["commands"] for k in ("typecheck", "lint", "lintFile")):
            return {"skipped": True, "reason": "no checks found", "partRoot": manifest["partRoot"],
                    "dropped": m["dropped"]}
        return m


FAKE_TOOL = "#!/bin/sh\nexit 0\n"
try:  # the real Go typecheck command (writes no binary into the part)
    from cook_detect import GO_BUILD
except ImportError:
    GO_BUILD = "go build -o /dev/null ./..."


class PartsBase(Base):
    """React frontend + Go backend; fake `go`/`gofmt` on PATH (no Go needed)."""

    detect = StubDetect

    def setUp(self):
        super().setUp()
        self._orig_detect = cook_stack.load_detect
        cook_stack.load_detect = lambda: self.detect
        # These tests cover custom stacks, with Go as the language cook had no stack
        # for. v1.11.0 ships one, so hide it here; TestGoStack covers the real stack.
        self._orig_stacks = cook_stack.load_stacks
        cook_stack.load_stacks = lambda: {k: v for k, v in self._orig_stacks().items() if k not in ("go", "rust", "kotlin")}
        self.bin = self.tmp / "bin"
        self.bin.mkdir()
        for tool in ("go", "gofmt"):
            self.fake_tool(tool)
        # These tests expect golangci-lint to be missing; shadow a real install so the
        # result does not depend on the machine (a test calls fake_tool to add it).
        self.fake_tool("golangci-lint", "#!/bin/sh\necho 'golangci-lint: command not found' >&2\nexit 127\n")
        self._path = os.environ["PATH"]
        os.environ["PATH"] = f"{self.bin}:{self._path}"

    def tearDown(self):
        os.environ["PATH"] = self._path
        cook_stack.load_detect = self._orig_detect
        cook_stack.load_stacks = self._orig_stacks
        super().tearDown()

    def fake_tool(self, name, body=FAKE_TOOL):
        f = self.bin / name
        f.write_text(body)
        f.chmod(0o755)

    def react_go(self, frontend="frontend", backend="backend", lockfile="package-lock.json"):
        pkg = {"name": "web", "private": True, "dependencies": {"react": "^19.0.0"}}
        self.write(f"{frontend}/package.json", json.dumps(pkg, indent=2) + "\n")
        if lockfile:
            self.write(f"{frontend}/{lockfile}", "{}\n")
        self.write(f"{frontend}/src/App.tsx", "export const App = () => null;\n")
        self.write(f"{backend}/go.mod", "module example.com/api\n\ngo 1.24\n")
        self.write(f"{backend}/main.go", "package main\n\nfunc main() {}\n")

    def lock(self) -> dict:
        return json.loads((self.root / ".cook/stack.lock.json").read_text())

    @staticmethod
    def part(data: dict, root: str) -> dict:
        return next(p for p in data["parts"] if p["root"] == root)


class TestParts(PartsBase):
    def test_react_go_gate_and_lock(self):
        self.react_go()
        self.commit()
        code, out = run(self.root, "setup", "--no-install")
        self.assertEqual(code, 0, out)
        for want in ("cook setup - 2 parts in this repo", "Part frontend/: cook stack web",
                     "Install (skipped: --no-install) (in frontend/): npm install -D",
                     "Part backend/: custom stack custom-backend (go), built from go.mod",
                     f"typecheck: `{GO_BUILD}` - passed", "lintFile: `gofmt -l {file}` - passed",
                     "test: `go test ./...` - not run (hooks never run tests)",
                     "lint: `golangci-lint run` - exit 127", "cook ran these commands once to check them.",
                     "Create: .cook/stacks/backend/stack.json", "frontend/.cook/web/floor/sgconfig.yml",
                     "Hooks: .claude/settings.json: PreToolUse, PostToolUse, Stop"):
            self.assertIn(want, out)
        lock = self.gate()
        self.assertIn("repoId", lock)
        self.assertEqual(lock["repoId"], cook_stack.repo_id(self.root))
        self.assertEqual([p["root"] for p in lock["parts"]], ["backend", "frontend"])
        fe, be = self.part(lock, "frontend"), self.part(lock, "backend")
        self.assertEqual((fe["root"], fe["source"], fe["stack"], fe["packageManager"]), ("frontend", "cook", "web", "npm"))
        self.assertEqual((be["root"], be["source"], be["stackVersion"], be["language"], be["customStack"]),
                         ("backend", "custom", "custom", "go", ".cook/stacks/backend/stack.json"))
        self.assertEqual(be["commands"], {"typecheck": GO_BUILD, "lint": "go vet ./...",
                                          "lintFile": "gofmt -l {file}", "test": "go test ./..."})
        self.assertEqual(be["repoId"], lock["repoId"])
        paths = {c["path"] for c in lock["changes"]}
        self.assertIn(".cook/stacks/backend/stack.json", paths)
        self.assertIn("frontend/.gitignore", paths)
        self.assertIn(".claude/settings.json", paths)
        self.assertFalse(any(p.startswith(("backend/", ".cook/web")) for p in paths), paths)

    def test_stack_file_and_hook_routing(self):
        self.react_go()
        self.commit()
        run(self.root, "setup", "--no-install", "--apply")
        sj = json.loads((self.root / ".cook/stacks/backend/stack.json").read_text())
        self.assertEqual((sj["source"], sj["partRoot"], sj["repoId"]), ("custom", "backend", self.lock()["repoId"]))
        self.assertNotIn("candidates", sj)
        self.assertEqual(sj["dropped"][0]["command"], "golangci-lint run")
        import cook_hook
        lock = self.lock()
        part, relp = cook_hook.route(self.root, lock, (self.root / "frontend/src/App.tsx").resolve())
        self.assertEqual((part["stack"], relp), ("web", "src/App.tsx"))
        part, relp = cook_hook.route(self.root, lock, (self.root / "backend/main.go").resolve())
        self.assertEqual((part["source"], relp), ("custom", "main.go"))
        s = json.loads((self.root / ".claude/settings.json").read_text())
        self.assertEqual(sorted(s["hooks"]), ["PostToolUse", "PreToolUse", "Stop"])
        self.assertFalse((self.root / "frontend/.claude/settings.json").exists())

    def test_layered_subpart_backup_at_repo_root(self):
        self.react_go()
        self.write("frontend/tsconfig.json", '{\n  "compilerOptions": {}\n}\n')
        lock = self.gate()
        ch = next(c for c in lock["changes"] if c["path"] == "frontend/tsconfig.json")
        self.assertEqual((ch["action"], ch["backup"]), ("layered", ".cook/backup/frontend/tsconfig.json"))
        self.assertEqual(self.part(lock, "frontend")["mode"], "layered")

    def test_remove_leaves_tree_and_custom_stack_edits(self):
        self.react_go()
        self.commit()
        run(self.root, "setup", "--no-install", "--apply")
        code, out = run(self.root, "remove")
        self.assertIn(".cook/stacks/backend/stack.json: delete (cook created it)", out)
        sj = self.root / ".cook/stacks/backend/stack.json"
        sj.write_text(sj.read_text().replace("go vet", "go vet -v"))
        code, out = run_json(self.root, "remove", "--apply")
        self.assertTrue(any(".cook/stacks/backend/stack.json" in w for w in out["warnings"]))
        self.assertTrue(sj.is_file(), "an edited custom stack is left")
        self.assertEqual(changed_paths(self.root), {".cook/stacks/backend/stack.json"})
        shutil.rmtree(self.root / ".cook")
        self.assertEqual(porcelain(self.root), [])

    def test_skipped_part_has_no_tools(self):
        self.react_go()
        self.write("tools/pubspec.yaml", "name: t\n")
        self.commit()
        code, out = run(self.root, "setup", "--no-install")
        self.assertEqual(code, 0, out)
        self.assertIn("Part tools/: skipped - no checks found", out)
        lock = self.gate()
        self.assertEqual([p["root"] for p in lock["parts"]], ["backend", "frontend"])
        self.assertFalse(any("tools" in c["path"] for c in lock["changes"]))

    def test_skipped_part_lists_dropped_commands(self):
        self.react_go()
        self.write("api/package.json", json.dumps({"name": "api", "scripts": {"lint": "definitely-not-a-tool ."}}))
        code, out = run(self.root, "setup", "--no-install")
        self.assertEqual(code, 0, out)
        self.assertIn("Part api/: skipped - no checks found", out)
        self.assertIn("lint: `npm run lint` - exit 127", out)
        code, plan = run_json(self.root, "setup", "--no-install")
        self.assertEqual(self.part(plan, "api")["dropped"][0]["command"], "npm run lint")
        self.assertNotIn("api/", " ".join(plan["paths"]))

    def test_nothing_found_anywhere_is_a_decision(self):
        self.write("tools/pubspec.yaml", "name: t\n")
        self.write("docs/pubspec.yaml", "name: d\n")
        self.commit()
        code, out = run(self.root, "setup", "--apply")
        self.assertEqual(code, 2)
        self.assertIn("cook found nothing to check", out)
        self.assertIn("--part <folder>=", out)
        self.assertEqual(porcelain(self.root), [])

    def test_part_overrides(self):
        self.react_go()
        self.commit()
        code, out = run(self.root, "setup", "--part", "backend=skip")
        self.assertEqual(code, 0, out)
        self.assertIn("Part backend/: skipped - skipped with --part", out)
        self.assertNotIn("go build", out)
        code, plan = run_json(self.root, "setup", "--part", "./frontend/=skip")
        self.assertEqual([p["source"] for p in plan["parts"]], ["custom", "skip"])
        code, out = run(self.root, "setup", "--part", "backend=elixir")
        self.assertEqual(code, 2)
        self.assertIn("--part backend=python|web|custom|skip", out)
        code, out = run(self.root, "setup", "--part", "nowhere=web")
        self.assertEqual(code, 2)
        self.assertIn("does not exist", out)
        code, out = run(self.root, "setup", "--stack", "web")
        self.assertEqual(code, 2)
        self.assertIn("--stack works only when there is one", out)
        self.assertIn("--part <folder>=", out)
        code, out = run(self.root, "setup", "--part", "frontend=skip", "--part", "backend=skip")
        self.assertEqual(code, 2)
        self.assertEqual(porcelain(self.root), [])

    def test_ambiguous_part_asks_with_part_flag(self):
        self.react_go()
        self.write("frontend/pyproject.toml", '[project]\nname = "x"\n')
        code, out = run(self.root, "setup")
        self.assertEqual(code, 2)
        self.assertIn("frontend/ matches several stacks", out)
        self.assertIn("--part frontend=", out)
        code, plan = run_json(self.root, "setup", "--part", "frontend=web")
        self.assertEqual(code, 0)
        self.assertEqual(self.part(plan, "frontend")["stack"], "web")

    def test_package_manager_per_part(self):
        # workspace root: its lockfile serves a part with none of its own
        self.write("package.json", json.dumps({"name": "mono", "private": True, "workspaces": ["apps/*"]}))
        self.write("pnpm-lock.yaml", "lockfileVersion: '9.0'\n")
        self.react_go(frontend="apps/web", backend="services/api", lockfile=None)
        code, plan = run_json(self.root, "setup")
        self.assertEqual(code, 0, plan)
        self.assertEqual([p["root"] for p in plan["parts"]], ["apps/web", "services/api"])
        fe = self.part(plan, "apps/web")
        self.assertEqual(fe["packageManager"], "pnpm")
        self.assertIn("pnpm-lock.yaml", fe["install"][0]["touches"])
        self.assertIn("pnpm-lock.yaml", plan["backups"])

    def test_pm_flag_fills_parts_without_lockfile(self):
        self.react_go(lockfile=None)
        code, out = run(self.root, "setup")
        self.assertEqual(code, 2)
        self.assertIn("frontend/: No lockfile found", out)
        self.assertIn("--pm", out)
        code, plan = run_json(self.root, "setup", "--pm", "yarn")
        self.assertEqual(self.part(plan, "frontend")["install"][0]["cmd"][:3], ["yarn", "add", "-D"])

    def test_root_custom_part(self):
        self.write("go.mod", "module example.com/x\n\ngo 1.24\n")
        self.write("main.go", "package main\n\nfunc main() {}\n")
        lock = self.gate()
        self.assertEqual(lock["parts"][0]["root"], ".")
        self.assertEqual(lock["parts"][0]["customStack"], ".cook/stacks/root/stack.json")

    def test_backwards_compatible_single_root_part(self):
        """With a parts-aware detector, a one-part root repo plans exactly as v1.7.0."""
        self.web_project()
        self.write(".gitignore", "dist/\n")
        self.commit()
        code_a, out_a = run(self.root, "setup", "--no-install")
        jcode_a, plan_a = run_json(self.root, "setup", "--no-install")
        cook_stack.load_detect = lambda: None  # v1.7.0: no part detection at all
        code_b, out_b = run(self.root, "setup", "--no-install")
        jcode_b, plan_b = run_json(self.root, "setup", "--no-install")
        self.assertEqual((code_a, out_a), (code_b, out_b))
        self.assertEqual(plan_a, plan_b)
        self.assertIn("\nPlan:\ncook stack web ", out_a)
        self.assertTrue(out_a.startswith("./  (web)   Recommended: web"))
        cook_stack.load_detect = lambda: self.detect
        lock = self.gate()
        self.assertNotIn("repoId", lock)
        self.assertEqual(len(lock["parts"]), 1)

    def test_v17_lock_reads_fine(self):
        self.web_project()
        self.commit()
        run(self.root, "setup", "--no-install", "--apply")
        code, st = run_json(self.root, "status")
        self.assertEqual(code, 0)
        self.assertEqual(st["parts"][0]["stack"], "web")
        code, out = run(self.root, "update")
        self.assertIn("current", out)
        run(self.root, "remove", "--apply")
        self.assertEqual(porcelain(self.root), [])


class TestPartsStatusUpdate(PartsBase):
    def setup_applied(self):
        self.react_go()
        self.commit()
        code, out = run(self.root, "setup", "--no-install", "--apply")
        self.assertEqual(code, 0, out)

    def test_status_per_part(self):
        self.setup_applied()
        code, out = run(self.root, "status")
        self.assertEqual(code, 0, out)
        self.assertIn("at frontend (fresh) - current", out)
        self.assertIn("custom stack custom-backend at backend/ (go)", out)
        self.assertIn(f"  typecheck: {GO_BUILD}", out)
        self.assertNotIn("now available", out)

    def test_e4_copied_into_another_repo_is_refused(self):
        self.setup_applied()
        other = self.tmp / "other"
        shutil.copytree(self.root, other, ignore=shutil.ignore_patterns(".git"))
        git(other, "init", "-q")
        git(other, "-c", "user.email=o@o", "-c", "user.name=o", "add", "-A")
        git(other, "-c", "user.email=o@o", "-c", "user.name=o", "commit", "-qm", "another repo")
        self.assertNotEqual(cook_stack.repo_id(other), cook_stack.repo_id(self.root))
        code, out = run(other, "status")
        self.assertEqual(code, 2)
        self.assertIn("custom stack at backend/: made for a different repo - run setup again", out)
        self.assertNotIn(GO_BUILD, out)
        code, st = run_json(other, "status")
        self.assertFalse(self.part(st, "backend")["repoOk"])
        self.assertEqual(self.part(st, "backend")["commands"], {})
        code, out = run(other, "update", "--apply")
        self.assertEqual(code, 2)
        self.assertIn("made for a different repo", out)
        # the original repo is fine
        self.assertEqual(run(self.root, "status")[0], 0)

    def test_f2_cook_stack_now_available(self):
        self.setup_applied()
        orig = cook_stack.load_stacks

        def with_go():
            out = orig()
            out["go"] = (cook_stack.STACKS / "web", {"name": "go", "version": "0.1.0", "language": "go",
                                                     "detect": {"files": ["go.mod"], "weight": 10}})
            return out
        cook_stack.load_stacks = with_go
        try:
            code, out = run(self.root, "status")
            self.assertIn("a cook go stack is now available for backend/: switch with "
                          "`cook_stack.py update --part backend=go`", out)
            code, out = run(self.root, "update")
            self.assertEqual(code, 0, out)
            self.assertIn("a cook go stack is now available for backend/", out)
            self.assertEqual(self.part(self.lock(), "backend")["source"], "custom", "never switches by itself")
        finally:
            cook_stack.load_stacks = orig

    def test_update_redetects_custom_and_shows_diff(self):
        self.setup_applied()
        code, out = run(self.root, "update")
        self.assertIn("cook stack is current", out)
        self.assertIn("backend/: custom stack re-detected and re-proved - no change", out)
        self.fake_tool("golangci-lint")
        before = (self.root / ".cook/stack.lock.json").read_bytes()
        code, out = run(self.root, "update")
        self.assertEqual(code, 0, out)
        self.assertIn("lint: `go vet ./...` -> `golangci-lint run`", out)
        self.assertEqual((self.root / ".cook/stack.lock.json").read_bytes(), before, "dry run wrote")
        code, out = run(self.root, "update", "--apply", "--no-install")
        self.assertEqual(code, 0, out)
        self.assertEqual(self.part(self.lock(), "backend")["commands"]["lint"], "golangci-lint run")
        sj = json.loads((self.root / ".cook/stacks/backend/stack.json").read_text())
        self.assertEqual(sj["commands"]["lint"], "golangci-lint run")
        s = json.loads((self.root / ".claude/settings.json").read_text())
        self.assertEqual(len(s["hooks"]["PreToolUse"]), 1)
        run(self.root, "remove", "--apply")
        self.assertEqual(porcelain(self.root), [])

    def test_update_cook_part_version(self):
        self.setup_applied()
        lockp = self.root / ".cook/stack.lock.json"
        lock = self.lock()
        self.part(lock, "frontend")["stackVersion"] = "0.1.0"
        lockp.write_text(json.dumps(lock))
        cur = json.loads((COOK_ROOT / "stacks/web/stack.json").read_text())["version"]
        code, out = run(self.root, "update")
        self.assertEqual(code, 0, out)
        self.assertIn(f"frontend/: web 0.1.0 -> {cur}", out)
        code, data = run_json(self.root, "update")
        self.assertEqual(self.part(data["lock"], "frontend")["stackVersion"], cur)
        code, out = run(self.root, "update", "--apply", "--no-install")
        self.assertEqual(code, 0, out)
        self.assertEqual(self.part(self.lock(), "frontend")["stackVersion"], cur)
        run(self.root, "remove", "--apply")
        self.assertEqual(porcelain(self.root), [])

    def test_update_switches_custom_part_to_cook_stack(self):
        pkg = {"name": "web", "private": True, "dependencies": {"react": "^19.0.0"},
               "scripts": {"lint": "true"}}
        self.write("frontend/package.json", json.dumps(pkg, indent=2) + "\n")
        self.write("frontend/package-lock.json", "{}\n")
        self.write("frontend/src/a.ts", "export const a = 1;\n")
        self.write("backend/go.mod", "module x\n")
        self.write("backend/main.go", "package main\n")
        self.commit()
        code, out = run(self.root, "setup", "--no-install", "--apply", "--part", "frontend=custom")
        self.assertEqual(code, 0, out)
        self.assertEqual(self.part(self.lock(), "frontend")["source"], "custom")
        code, out = run(self.root, "update", "--part", "frontend=web")
        self.assertEqual(code, 0, out)
        self.assertIn("frontend/: custom stack -> cook stack web", out)
        code, out = run(self.root, "update", "--part", "frontend=web", "--apply", "--no-install")
        self.assertEqual(code, 0, out)
        fe = self.part(self.lock(), "frontend")
        self.assertEqual((fe["source"], fe["stack"]), ("cook", "web"))
        self.assertFalse((self.root / ".cook/stacks/frontend").exists())
        self.assertTrue((self.root / "frontend/vitest.config.ts").exists())
        # v1.9.0 hybrid: the part's own `npm run lint` stays (KEEP); cook adds no second linter.
        self.assertEqual((fe["commands"]["lint"], fe["origin"]["lint"]), ("npm run lint", "yours"))
        self.assertFalse((self.root / "frontend/eslint.config.js").exists())
        run(self.root, "remove", "--apply")
        self.assertEqual(porcelain(self.root), [])


class TestFixRound1(PartsBase):
    """v1.8.0 fix round 1: R1 safety net, R2, R3, R4/R5, G7, R8 leftovers, shared-line indent."""

    def test_r1_root_plus_skipped_parts_is_v170_path(self):
        self.web_project()
        self.write(".gitignore", "dist/\n")
        self.write("docs/pubspec.yaml", "name: d\n")  # a part with no checks
        self.commit()
        code_a, out_a = run(self.root, "setup", "--no-install")
        cook_stack.load_detect = lambda: None  # v1.7.0: no parts at all
        code_b, out_b = run(self.root, "setup", "--no-install")
        cook_stack.load_detect = lambda: self.detect
        note = "Note: docs/ not set up: no checks found\n"
        self.assertEqual(code_a, code_b)
        self.assertIn(note, out_a)
        self.assertEqual(out_a.replace(note, ""), out_b)
        lock = self.gate()
        self.assertNotIn("repoId", lock)
        self.assertEqual([p["root"] for p in lock["parts"]], ["."])

    def test_r1_not_applied_when_another_part_has_checks(self):
        self.web_project()
        self.write("api/go.mod", "module x\n")
        self.write("api/main.go", "package main\n")
        code, plan = run_json(self.root, "setup", "--no-install")
        self.assertEqual(code, 0, plan)
        self.assertEqual([(p["root"], p["source"]) for p in plan["parts"]], [(".", "cook"), ("api", "custom")])

    def test_r2_root_without_marker_is_a_part(self):
        self.write("tool.py", "print(1)\n")  # flat python scripts, no pyproject
        self.write("web/package.json", json.dumps({"name": "w", "dependencies": {"react": "^19.0.0"}}))
        self.write("web/package-lock.json", "{}\n")
        code, plan = run_json(self.root, "setup", "--no-install")
        self.assertEqual(code, 0, plan)
        self.assertEqual([(p["root"], p.get("stack")) for p in plan["parts"]], [(".", "python"), ("web", "web")])

    def test_r2_workspace_root_stays_out(self):
        self.write("package.json", json.dumps({"name": "m", "workspaces": ["apps/*"],
                                               "dependencies": {"react": "^19.0.0"}}))
        self.write("pnpm-lock.yaml", "lockfileVersion: '9.0'\n")
        self.react_go(frontend="apps/web", backend="services/api", lockfile=None)
        code, plan = run_json(self.root, "setup", "--no-install")
        self.assertEqual(code, 0, plan)
        self.assertNotIn(".", [p["root"] for p in plan["parts"]])

    def test_r3_slug_collisions(self):
        self.assertEqual(cook_stack.part_slugs(["root", "apps/web", ".", "apps-web"]),
                         {".": "root", "apps-web": "apps-web", "apps/web": "apps-web-2", "root": "root-2"})
        self.assertEqual(cook_stack.part_slugs(["root"]), {"root": "root-2"})
        for d in (".", "apps/web", "apps-web", "root"):
            self.write(f"{d}/go.mod", "module x\n")
            self.write(f"{d}/main.go", "package main\n")
        code, plan = run_json(self.root, "setup", "--no-install")
        self.assertEqual(code, 0, plan)
        files = {p["root"]: (p["file"], p["stack"]) for p in plan["parts"]}
        self.assertEqual(files, {
            ".": (".cook/stacks/root/stack.json", "custom-root"),
            "apps-web": (".cook/stacks/apps-web/stack.json", "custom-apps-web"),
            "apps/web": (".cook/stacks/apps-web-2/stack.json", "custom-apps-web-2"),
            "root": (".cook/stacks/root-2/stack.json", "custom-root-2")})
        lock = self.gate()
        self.assertEqual({p["root"]: p["customStack"] for p in lock["parts"]},
                         {r: f for r, (f, _n) in files.items()})

    def test_r4_r5_repo_ids_and_git_fill(self):
        self.write("backend/go.mod", "module x\n")
        self.write("backend/main.go", "package main\n")
        git(self.root, "init", "-q")  # set up before the first commit
        code, out = run(self.root, "setup", "--no-install", "--apply")
        self.assertEqual(code, 0, out)
        lock = self.lock()
        sj = self.root / ".cook/stacks/backend/stack.json"
        ids = cook_stack.repo_ids(self.root)
        self.assertIsNone(lock["repoIds"]["git"])
        self.assertEqual(lock["repoIds"], {"git": None, "path": ids["path"]})
        self.assertEqual(lock["repoId"], ids["path"])
        self.assertEqual(json.loads(sj.read_text())["repoIds"], lock["repoIds"])
        self.assertEqual(self.part(lock, "backend")["repoIds"], lock["repoIds"])
        git(self.root, "add", "backend")
        git(self.root, "-c", "user.email=t@t", "-c", "user.name=t", "commit", "-qm", "first")
        # R5: path still matches after the first commit
        code, out = run(self.root, "status")
        self.assertEqual(code, 0, out)
        self.assertIn("custom stack custom-backend at backend/", out)
        self.assertIn("update --apply", out)
        # a clone made now cannot use it (no git id recorded yet)
        clone = self.tmp / "clone"
        git(self.tmp, "clone", "-q", str(self.root), str(clone))
        shutil.copytree(self.root / ".cook", clone / ".cook")
        self.assertEqual(run(clone, "status")[0], 2)
        # update dry run says so and writes nothing; --apply fills the git id
        before = (self.root / ".cook/stack.lock.json").read_bytes()
        code, out = run(self.root, "update")
        self.assertEqual(code, 0, out)
        self.assertIn("Run again with --apply to record its git identity", out)
        self.assertEqual((self.root / ".cook/stack.lock.json").read_bytes(), before)
        code, out = run(self.root, "update", "--apply")
        self.assertEqual(code, 0, out)
        self.assertIn("Recorded its git identity", out)
        now = cook_stack.repo_ids(self.root)
        lock = self.lock()
        self.assertEqual(lock["repoIds"], {"git": now["git"], "path": now["path"]})
        self.assertEqual(lock["repoId"], now["git"])
        self.assertEqual(json.loads(sj.read_text())["repoIds"]["git"], now["git"])
        self.assertNotIn("update --apply", run(self.root, "status")[1])
        # the clone now works (git id matches, path does not)
        shutil.rmtree(clone / ".cook")
        shutil.copytree(self.root / ".cook", clone / ".cook")
        self.assertEqual(run(clone, "status")[0], 0)
        # the stack file was refreshed in the lock: remove deletes it with no warning
        code, out = run_json(self.root, "remove", "--apply")
        self.assertEqual(out["warnings"], [])
        self.assertEqual(porcelain(self.root), [])

    def test_r5_legacy_repo_id_string_still_read(self):
        self.react_go()
        self.commit()
        run(self.root, "setup", "--no-install", "--apply")
        lockp, sj = self.root / ".cook/stack.lock.json", self.root / ".cook/stacks/backend/stack.json"
        lock = self.lock()
        lock.pop("repoIds")
        self.part(lock, "backend").pop("repoIds")
        m = json.loads(sj.read_text())
        m.pop("repoIds")
        sj.write_text(json.dumps(m))
        lockp.write_text(json.dumps(lock))
        code, out = run(self.root, "status")
        self.assertEqual(code, 0, out)
        self.assertNotIn("different repo", out)

    def test_g7_skill_goes_to_repo_root(self):
        self.react_go()
        code, out = run(self.root, "setup", "--no-install")
        self.assertIn("\n    .claude/skills/cook-web/SKILL.md\n", out)
        self.assertNotIn("frontend/.claude/skills", out)
        lock = self.gate()
        self.assertIn(".claude/skills/cook-web/SKILL.md", [c["path"] for c in lock["changes"]])

    def test_g7_two_parts_one_copy_and_existing_kept(self):
        for d in ("apps/a", "apps/b"):
            self.write(f"{d}/package.json", json.dumps({"name": d[-1], "dependencies": {"react": "^19.0.0"}}))
            self.write(f"{d}/package-lock.json", "{}\n")
        lock = self.gate()
        self.assertEqual([c["path"] for c in lock["changes"]].count(".claude/skills/cook-web/SKILL.md"), 1)
        self.write(".claude/skills/cook-web/SKILL.md", "mine\n")
        git(self.root, "add", "-A")
        git(self.root, "-c", "user.email=t@t", "-c", "user.name=t", "commit", "-qm", "skill")
        code, out = run(self.root, "setup", "--no-install", "--apply")
        self.assertEqual(code, 0, out)
        self.assertIn("kept the existing .claude/skills/cook-web/SKILL.md at the repo root", out)
        self.assertEqual((self.root / ".claude/skills/cook-web/SKILL.md").read_text(), "mine\n")
        run(self.root, "remove", "--apply")
        self.assertEqual(porcelain(self.root), [])

    def test_shared_lines_not_under_skipped_part(self):
        self.react_go()
        self.write("tools/pubspec.yaml", "name: t\n")
        code, out = run(self.root, "setup", "--no-install")
        self.assertIn("Part tools/: skipped - no checks found\nFor the whole repo:\n  Hooks: .claude/settings.json", out)

    def test_r8_leftovers_shown(self):
        orig = StubDetect.prove

        def prove(repo, manifest, timeout=120):
            res = orig(repo, manifest, timeout)
            res["leftovers"] = ["coverage.out"] if manifest["partRoot"] == "backend" else ["junk/"]
            return res
        self.detect = type("D", (StubDetect,), {"prove": staticmethod(prove)})
        self.react_go()
        self.write("tools/pubspec.yaml", "name: t\n")
        code, out = run(self.root, "setup", "--no-install")
        self.assertIn("Note: running the checks for backend/ left behind: backend/coverage.out", out)
        self.assertIn("Note: running the checks for tools/ left behind: tools/junk/", out)
        self.commit()
        run(self.root, "setup", "--no-install", "--apply")
        self.assertNotIn("leftovers", json.loads((self.root / ".cook/stacks/backend/stack.json").read_text()))


@unittest.skipIf(cook_stack.load_layer() is None, "scripts/cook_layer.py not present")
class TestPartsRealLayer(PartsBase):
    def setUp(self):
        super().setUp()
        cook_stack.load_layer = self._orig_layer

    def test_layered_subpart_real_layer(self):
        self.react_go()
        self.write("frontend/tsconfig.json", '{\n  // mine\n  "compilerOptions": { "strict": false }\n}\n')
        self.write("frontend/eslint.config.js", "export default [\n  { rules: {} },\n];\n")
        lock = self.gate()
        acts = {c["path"]: (c["action"], c["backup"]) for c in lock["changes"]}
        self.assertEqual(acts["frontend/tsconfig.json"], ("layered", ".cook/backup/frontend/tsconfig.json"))
        self.assertEqual(acts["frontend/eslint.config.js"][0], "layered")
        self.assertTrue(any(p.startswith("frontend/.cook/web/") for p in acts))


class TestGoStack(Base):
    """v1.11.0: the shipped go stack. Fake go / golangci-lint / ast-grep on PATH."""

    def setUp(self):
        super().setUp()
        cook_stack.load_layer = self._orig_layer   # the real cook_layer: _plan_go is under test
        self.bin = self.tmp / "bin"
        self.bin.mkdir()
        self._path = os.environ["PATH"]
        os.environ["PATH"] = f"{self.bin}:/usr/bin:/bin"
        self.write("go.mod", "module example.com/svc\n\ngo 1.26\n")
        self.write("main.go", "package main\n\nfunc main() {}\n")

    def tearDown(self):
        os.environ["PATH"] = self._path
        super().tearDown()

    def tool(self, name, version_line):
        f = self.bin / name
        f.write_text(f"#!/bin/sh\necho '{version_line}'\nexit 0\n")
        f.chmod(0o755)

    def all_tools(self):
        self.tool("go", "go version go1.27.5 darwin/arm64")
        self.tool("golangci-lint", "golangci-lint has version 2.16.0 built with go1.27.5")
        self.tool("ast-grep", "ast-grep 0.51.4")

    def plan(self):
        return cook_stack.plan_setup(self.root, "go", None)

    def test_fresh_plan_installs_nothing_and_copies_config(self):
        self.all_tools()
        p = self.plan()
        self.assertEqual((p.pm, p.mode, p.blockers, p.install, p.packages), ("go", "fresh", [], [], []))
        paths = {op["path"] for op in p.ops}
        self.assertIn(".golangci.yml", paths)
        self.assertIn(".cook/go/floor/rules/sql-string-building.yml", paths)
        self.assertEqual(p.commands["floor"], "ast-grep scan -c .cook/go/floor/sgconfig.yml")

    def test_missing_or_old_tool_blocks(self):
        self.tool("go", "go version go1.25.9 darwin/arm64")
        self.tool("ast-grep", "ast-grep 0.51.4")
        blockers = self.plan().blockers
        self.assertTrue(any(b.startswith("go 1.25.9 is older than this stack needs (>=1.26)") for b in blockers), blockers)
        self.assertTrue(any(b.startswith("golangci-lint is not installed") for b in blockers), blockers)
        self.assertFalse(any(b.startswith("ast-grep") for b in blockers), blockers)

    def test_own_golangci_config_is_kept_and_gaps_listed(self):
        self.all_tools()
        self.write(".golangci.yml", 'version: "2"\nlinters:\n  enable:\n    - gosec\n  disable:\n    - errcheck\n')
        p = self.plan()
        self.assertEqual(p.mode, "layered")
        self.assertNotIn(".golangci.yml", {op["path"] for op in p.ops if op["kind"] == "create"})
        self.assertEqual(p.lint_configs, [".golangci.yml"])
        line = next(r for r in p.report if r.startswith("Kept the project's .golangci.yml (golangci-lint"))
        self.assertIn("noctx", line)
        self.assertIn("errcheck", line)          # switched off in the project's own config
        self.assertNotIn("gosec,", line)          # already on

    def test_v1_config_gets_migrate_hint(self):
        self.all_tools()
        self.write(".golangci.yml", "linters:\n  enable-all: true\n")
        self.assertTrue(any("golangci-lint migrate" in r for r in self.plan().report))

    def test_pm_flag_refused(self):
        self.all_tools()
        with self.assertRaises(cook_stack.Decision):
            cook_stack.plan_setup(self.root, "go", "npm")

    # v1.11.0 scope 2: security rules built from the code (floor/candidates)
    CAND = ".cook/go/floor/rules/template-unescaped-variable.yml"

    def real_ast_grep(self):
        sg = shutil.which("ast-grep", path=self._path)
        if not sg:
            self.skipTest("ast-grep not installed")
        (self.bin / "ast-grep").symlink_to(sg)
        self.tool("go", "go version go1.27.5 darwin/arm64")
        self.tool("golangci-lint", "golangci-lint has version 2.16.0 built with go1.27.5")

    def floor_paths(self, plan):
        return {op["path"] for op in plan.ops if op["kind"] == "floor"}

    def test_candidate_rule_added_when_code_uses_risk_area(self):
        self.real_ast_grep()
        self.write("web/page.go", 'package web\n\nimport "html/template"\n\n'
                                  "func Page(s string) template.HTML { return template.HTML(s) }\n")
        p = self.plan()
        self.assertIn(self.CAND, self.floor_paths(p))
        self.assertNotIn(".cook/go/floor/rules/gorm-sql-string-building.yml", self.floor_paths(p))
        ev = p.floor_candidates["floor.template-unescaped-variable"]
        self.assertEqual((ev["uses"], ev["hits"]), (["web/page.go:3"], ["web/page.go:5"]))

    def test_candidate_rule_proposed_on_import_alone(self):
        self.real_ast_grep()
        self.write("web/page.go", 'package web\n\nimport "html/template"\n\nvar T = template.New("x")\n')
        p = self.plan()
        self.assertIn(self.CAND, self.floor_paths(p))
        self.assertEqual(p.floor_candidates["floor.template-unescaped-variable"]["hits"], [])

    def test_no_candidate_rules_without_their_code(self):
        self.real_ast_grep()
        p = self.plan()
        self.assertFalse(any("candidates" in x or x.endswith(("template-unescaped-variable.yml",
                                                               "gorm-sql-string-building.yml"))
                             for x in self.floor_paths(p)))
        self.assertEqual(p.floor_candidates, {})

    def test_candidate_rule_kept_once_added(self):
        self.all_tools()   # fake ast-grep: no scan result, the rule still stays
        p = cook_stack.plan_setup(self.root, "go", None, floor_keep={"gorm-sql-string-building"})
        self.assertIn(".cook/go/floor/rules/gorm-sql-string-building.yml", self.floor_paths(p))
        self.assertTrue(p.floor_candidates["floor.gorm-sql-string-building"]["kept"])

    def test_candidate_row_explains_itself(self):
        cp = cook_stack.load_pieces()
        row = cp._floor_row(cp._Ctx({"kind": "go", "cookStack": "go", "floorCandidates": {
            "floor.template-unescaped-variable": {"uses": ["a.go:3"], "hits": ["a.go:9", "b.go:2"]}}}),
            "floor.template-unescaped-variable")
        self.assertEqual((row["choice"], row["option"]), ("ADD", "on"))
        self.assertEqual(row["why"], "built from your code: a.go:9 matches (+1 more)")


class TestKotlinStack(Base):
    """v1.25.0: the shipped kotlin stack. Fake java / ktlint / ast-grep on PATH and a fake ./gradlew."""

    SERVER = 'plugins { kotlin("jvm") version "2.5.0" }\n'

    def setUp(self):
        super().setUp()
        cook_stack.load_layer = self._orig_layer
        self.bin = self.tmp / "bin"
        self.bin.mkdir()
        self._env = {k: os.environ.get(k) for k in ("PATH", "JAVA_HOME")}
        os.environ["PATH"] = f"{self.bin}:/usr/bin:/bin"
        os.environ.pop("JAVA_HOME", None)
        self.write("build.gradle.kts", self.SERVER)
        self.write("src/main/kotlin/A.kt", "val a = 1\n")
        self.tool("java", "echo 'openjdk version \"21.0.13.1\"' >&2")
        self.tool("ast-grep", "echo 'ast-grep 0.51.4'")
        self.tool("ktlint", "exit 0")
        self.gradlew("exit 0")

    def tearDown(self):
        for k, v in self._env.items():
            os.environ.pop(k, None) if v is None else os.environ.__setitem__(k, v)
        super().tearDown()

    def tool(self, name, body, folder=None):
        f = (folder or self.bin) / name
        f.write_text(f"#!/bin/sh\n{body}\n")
        f.chmod(0o755)

    def gradlew(self, body):
        self.tool("gradlew", body, self.root)

    def plan(self, **kw):
        return cook_stack.plan_setup(self.root, "kotlin", None, **kw)

    def lock_part(self):
        return json.loads((self.root / ".cook/stack.lock.json").read_text())["parts"][0]

    def test_new_server(self):
        p = self.plan()
        self.assertEqual((p.pm, p.blockers, p.install, p.packages), ("gradle", [], [], []))
        self.assertEqual({k: p.commands[k] for k in ("typecheck", "lintFile", "test")},
                         {"typecheck": "./gradlew testClasses --continue", "test": "./gradlew test",
                          "lintFile": "ktlint --relative --log-level=none {file}"})
        self.assertNotIn("lint", p.commands)
        self.assertIn(".editorconfig", {op["path"] for op in p.ops if op["kind"] == "create"})

    def test_android_lint_replaces_the_compile_check(self):
        self.write("build.gradle.kts", 'plugins { id("com.android.application") }\n')
        cmds = self.plan().commands
        self.assertEqual((cmds.get("typecheck"), cmds["lint"]), (None, "./gradlew lint --continue"))

    def test_ktlint_per_edit_only_where_it_fits(self):
        def got():
            p = self.plan()
            return "lintFile" in p.commands, ".editorconfig" in {op["path"] for op in p.ops}, " ".join(p.report)
        self.write(".editorconfig", "[*]\nindent_size = 2\n")
        self.assertEqual(got()[:2], (False, False))
        self.write(".editorconfig", "[*.kt]\nktlint_code_style = android_studio\n")
        self.assertEqual(got()[:2], (True, False))
        (self.root / ".editorconfig").unlink()
        self.write("src/main/kotlin/Big.kt", "// line\n" * 1200)
        self.assertEqual(got()[:2], (False, False))
        (self.root / "src/main/kotlin/Big.kt").unlink()
        self.tool("ktlint", "[ \"$1\" = --version ] && echo 2.0.0 && exit 0; exit 1")   # the broken 2.0.0 Mac program
        self.assertEqual((got()[0], "fails on a correct file" in got()[2]), (False, True))
        (self.bin / "ktlint").unlink()
        self.assertIn("ktlint is not installed", got()[2])
        self.write("build.gradle.kts", self.SERVER + 'plugins { id("org.jlleitschuh.gradle.ktlint") }\n')
        self.assertIn("ktlintCheck", self.plan().commands["lint"])

    def test_java_only_projects_stay_custom(self):
        self.write("build.gradle.kts", "plugins { java }\n")
        self.assertIn("kotlin", cook_stack.detect_stacks(self.root, cook_stack.load_stacks()))
        (self.root / "src/main/kotlin/A.kt").unlink()
        self.assertNotIn("kotlin", cook_stack.detect_stacks(self.root, cook_stack.load_stacks()))

    def test_blockers(self):
        self.tool("java", "echo 'openjdk version \"11.0.2\"' >&2")
        self.assertIn("Java 11.0.2 is older", self.plan().blockers[0])
        self.tool("java", "echo 'Unable to locate a Java Runtime.' >&2; exit 1")
        (self.root / "gradlew").unlink()
        (self.bin / "ast-grep").unlink()
        os.environ["PATH"] = str(self.bin)   # GitHub's machines have their own Gradle in /usr/bin
        text = " ".join(self.plan().blockers)
        for word in ("Java was not found", "no Gradle wrapper", "ast-grep"):
            self.assertIn(word, text)

    def test_a_missing_task_is_left_out_and_an_untried_command_is_kept(self):
        self.write("build.gradle.kts", 'plugins { id("com.android.application"); id("io.gitlab.arturbosch.detekt") }\n')
        self.gradlew("case \"$*\" in *detektMain*) echo \"Task 'detektMain' not found in root project 'x'.\"; exit 1;; esac; exit 0")
        self.commit()
        code, out = run(self.root, "setup", "--apply")
        self.assertEqual(code, 0, out)
        self.assertIn("no Gradle task detektMain", out)
        self.assertEqual(self.lock_part()["commands"]["lint"], "./gradlew lint --continue")
        self.gradlew("echo '> SDK location not found. Define one'; exit 1")
        code, out = run(self.root, "update", "--apply", "--force")
        self.assertEqual(code, 0, out)
        self.assertEqual(self.lock_part()["commands"]["lint"], "./gradlew lint detektMain --continue")

    def test_apply_and_remove(self):
        self.commit()
        code, out = run(self.root, "setup", "--apply")
        self.assertEqual(code, 0, out)
        self.assertEqual((self.lock_part()["stack"], self.lock_part()["packageManager"]), ("kotlin", "gradle"))
        self.assertTrue((self.root / ".claude/skills/cook-kotlin/SKILL.md").is_file())
        code, out = run(self.root, "remove", "--apply")
        self.assertEqual(code, 0, out)
        self.assertEqual(porcelain(self.root), [])


class TestRustStack(Base):
    """v1.24.0: the shipped rust stack. Fake rustc / clippy / rustfmt / ast-grep on PATH."""

    PKG = '[package]\nname = "app"\nversion = "0.1.0"\nedition = "2024"\n\n[dependencies]\n'

    def setUp(self):
        super().setUp()
        cook_stack.load_layer = self._orig_layer
        self.bin = self.tmp / "bin"
        self.bin.mkdir()
        self._path = os.environ["PATH"]
        os.environ["PATH"] = f"{self.bin}:/usr/bin:/bin"
        self.write("Cargo.toml", self.PKG)
        self.write("src/main.rs", "fn main() {}\n")
        for name, line in (("rustc", "rustc 1.101.0 (6b5fa4792 2026-12-16)"), ("cargo-clippy", "clippy 0.1.101 (x)"),
                           ("rustfmt", "rustfmt 1.12.0-stable (x)"), ("ast-grep", "ast-grep 0.51.4")):
            self.tool(name, f"echo '{line}'")

    def tearDown(self):
        os.environ["PATH"] = self._path
        super().tearDown()

    def tool(self, name, body):
        f = self.bin / name
        f.write_text(f"#!/bin/sh\n{body}\n")
        f.chmod(0o755)

    def plan(self, **kw):
        return cook_stack.plan_setup(self.root, "rust", None, **kw)

    def layered(self, plan):
        return [op["path"] for op in plan.ops if op["kind"] == "layer"]

    def test_new_project_gets_lints_and_removal_restores_the_file(self):
        p = self.plan()
        self.assertEqual((p.pm, p.blockers, p.install, p.packages), ("cargo", [], [], []))
        self.assertEqual(self.layered(p), ["Cargo.toml"])
        created = {op["path"] for op in p.ops if op["kind"] == "create"}
        self.assertLessEqual({"clippy.toml", "deny.toml", ".cargo/config.toml"}, created)
        layer = cook_stack.load_layer()
        change = next(c for c in layer.apply(self.root, p.layer_plan) if c["path"] == "Cargo.toml")
        text = (self.root / "Cargo.toml").read_text()
        self.assertEqual(tomllib.loads(text)["lints"]["clippy"]["unwrap_used"], "warn")
        (self.root / "Cargo.toml").write_text(text.replace("[dependencies]\n", '[dependencies]\nanyhow = "1"\n'))
        self.assertIsNone(layer.revert(self.root, change))
        self.assertEqual((self.root / "Cargo.toml").read_text(), self.PKG + 'anyhow = "1"\n')

    def test_existing_project_is_left_alone_but_an_update_keeps_cooks_lints(self):
        self.write("src/big.rs", "// line\n" * 1200)
        p = self.plan()
        self.assertEqual(self.layered(p), [])
        self.assertTrue(any("strict lints were not added" in r for r in p.report), p.report)
        kept = cook_stack.lock_floor_stems({"pieces": {}, "lintsAdded": True})
        self.assertEqual(self.layered(self.plan(floor_keep=kept)), ["Cargo.toml"])

    def test_workspace_crates_share_the_lints(self):
        self.write("Cargo.toml", '[workspace]\nmembers = [".", "crates/*"]\nexclude = ["crates/old"]\n\n' + self.PKG
                   + 'util = { path = "util" }\n')
        for d in ("crates/a", "crates/old", "util"):
            self.write(f"{d}/Cargo.toml", '[package]\nname = "x"')
        p = self.plan()
        self.assertEqual(self.layered(p), ["Cargo.toml", "crates/a/Cargo.toml", "util/Cargo.toml"])
        by_path = {a["path"]: tomllib.loads(a["content"]) for a in p.layer_plan.actions}
        self.assertIn("clippy", by_path["Cargo.toml"]["workspace"]["lints"])
        self.assertEqual({str(d["lints"]) for d in by_path.values()}, {"{'workspace': True}"})

    def test_own_lints_are_kept_and_compared(self):
        self.write("Cargo.toml", self.PKG + '\n[lints.clippy]\nunwrap_used = "allow"\npanic = { level = "warn" }\n')
        self.write(".clippy.toml", "")
        p = self.plan()
        self.assertEqual((self.layered(p), p.mode), ([], "layered"))
        self.assertNotIn("clippy.toml", {op["path"] for op in p.ops if op["kind"] == "create"})
        line = next(r for r in p.report if r.startswith("Kept the project's [lints]"))
        self.assertIn("string_slice", line)
        self.assertNotIn("panic", line)
        diffs = cook_stack.load_layer().differences(self.root, p.stack_dir, p.manifest)
        self.assertEqual([d["setting"] for d in diffs], ["lints.clippy.unwrap_used"])

    def test_nightly_benchmark_is_left_out(self):
        self.write("benches/b.rs", "#![feature(test)]\nfn main() {}\n")
        self.assertIn("--lib --bins --tests --examples", self.plan().commands["lint"])

    def test_pinned_version_that_is_missing_blocks_without_a_download(self):
        self.tool("rustc", 'if [ "$RUSTUP_AUTO_INSTALL" != 0 ]; then echo "rustc 1.98.0 (x)"; exit 0; fi\n'
                           "echo \"error: toolchain '1.98.0' is not installed\" >&2; exit 1")
        blockers = self.plan().blockers
        self.assertEqual(len(blockers), 1, blockers)
        self.assertIn("toolchain '1.98.0' is not installed", blockers[0])

    def test_old_or_missing_tool_blocks(self):
        self.tool("rustc", "echo 'rustc 1.80.0 (x)'")
        (self.bin / "rustfmt").unlink()
        blockers = self.plan().blockers
        self.assertTrue(any(b.startswith("rustc 1.80.0 is older") for b in blockers), blockers)
        self.assertTrue(any(b.startswith("rustfmt is not installed") for b in blockers), blockers)

    def test_table_offers_cooks_commands_not_its_own_guesses(self):
        cp = cook_stack.load_pieces()
        plan = {"commands": self.plan().commands, "ops": [], "packages": []}
        ctx = cp._Ctx({"kind": "rust", "cookStack": "rust", "cookPlan": plan, "custom": {
            "commands": {"typecheck": "cargo check", "lint": "make lint"},
            "candidates": {"typecheck": ["cargo check"], "lint": ["make lint", "cargo clippy -- -D warnings"]}}})
        self.assertEqual(ctx.yours_options("types"), [])
        self.assertEqual([o["command"] for o in ctx.yours_options("lint")], ["make lint"])


@unittest.skipIf(cook_stack.load_detect() is None, "scripts/cook_detect.py not present yet")
class TestPartsRealDetect(PartsBase):
    """The React + Go gate against Agent A's real cook_detect (fake or real Go)."""

    def setUp(self):
        super().setUp()
        cook_stack.load_detect = self._orig_detect
        go = os.environ.get("COOK_GO_BIN")
        if go and Path(go, "go").exists():
            os.environ["PATH"] = f"{go}:{self._path}"  # real Go instead of the fakes

    def test_react_go_gate(self):
        self.react_go()
        code, out = run(self.root, "setup", "--no-install")
        self.assertEqual(code, 0, out)
        self.assertIn("cook ran these commands once to check them.", out)
        lock = self.gate()
        self.assertEqual([(p["root"], p["source"]) for p in lock["parts"]],
                         [("backend", "custom"), ("frontend", "cook")])
        be = self.part(lock, "backend")
        self.assertTrue({"typecheck", "lint", "lintFile"} & set(be["commands"]), be)
        self.assertEqual(be["language"], "go")

    def test_planted_broken_command_dropped(self):
        pkg = {"name": "api", "private": True, "scripts": {"lint": "definitely-not-a-tool ."}}
        self.react_go()
        self.write("api/package.json", json.dumps(pkg))
        code, plan = run_json(self.root, "setup", "--no-install")
        self.assertEqual(code, 0, plan)
        api = next(p for p in plan["parts"] if p["root"] == "api")
        if api["source"] == "custom":
            self.assertNotIn("definitely-not-a-tool", json.dumps(api["commands"]))
            self.assertTrue(any("definitely-not-a-tool" in d["command"] for d in api["dropped"]))
        else:
            self.assertEqual(api["source"], "skip")


# --------------------------------------------------------------------------
# v1.9.0: pieces, choices, lock v2 (real cook_detect, cook_layer, cook_pieces)


def load_v180():
    """The v1.8.0 cook_stack.py (git HEAD) as its own module, for the no-flag gate."""
    import importlib.util
    try:
        src = subprocess.run(["git", "show", "v1.8.0:scripts/cook_stack.py"], cwd=COOK_ROOT,
                             capture_output=True, text=True, check=True).stdout
    except (OSError, subprocess.CalledProcessError):
        return None
    d = Path(tempfile.mkdtemp(prefix="cook-v180-"))
    (d / "cook_stack_v180.py").write_text(src)
    spec = importlib.util.spec_from_file_location("cook_stack_v180", d / "cook_stack_v180.py")
    mod = importlib.util.module_from_spec(spec)
    sys.modules["cook_stack_v180"] = mod   # dataclasses look the module up
    spec.loader.exec_module(mod)
    mod.STACKS = cook_stack.STACKS
    shutil.rmtree(d, ignore_errors=True)
    return mod


V180 = load_v180()


class PiecesBase(Base):
    """Real cook_layer and cook_detect; a bin folder on PATH for fake tools."""

    def setUp(self):
        super().setUp()
        cook_stack.load_layer = self._orig_layer
        self.bin = self.tmp / "bin"
        self.bin.mkdir()
        self._path = os.environ["PATH"]
        os.environ["PATH"] = f"{self.bin}:{self._path}"

    def tearDown(self):
        os.environ["PATH"] = self._path
        super().tearDown()

    def fake_tool(self, name, body=FAKE_TOOL):
        f = self.bin / name
        f.write_text(body)
        f.chmod(0o755)

    def lock(self) -> dict:
        return json.loads((self.root / ".cook/stack.lock.json").read_text())

    @staticmethod
    def rows(plan: dict, root: str = ".") -> dict:
        part = next(p for p in plan["rows"]["parts"] if p["root"] == root)
        return {r["piece"]: r for r in part["rows"]}

    def python_project(self, extra: str = ""):
        self.write("pyproject.toml", '[project]\nname = "x"\nversion = "0.1.0"\n' + extra)
        self.write("app.py", "print('hi')\n")

    def apply_remove_clean(self, *args: str) -> dict:
        """The gate with extra setup flags: dry-run paths == applied paths, remove is clean."""
        return self.gate(*args)


class TestPiecesDefault(PiecesBase):
    """No new flags: the same files, packages and commands as v1.8.0."""

    def same_as_v180(self, *args: str):
        self.assertIsNotNone(V180, "git tag v1.8.0 not found: run `git fetch --tags --unshallow`")
        code, new = run_json(self.root, "setup", "--no-install", *args)
        self.assertEqual(code, 0, new)
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            V180.main(["setup", "--no-install", "--json", *args, "--project", str(self.root)])
        old = json.loads(buf.getvalue())
        self.assertEqual(set(new["paths"]), set(old["paths"]))
        self.assertEqual(new["packages"], old["packages"])
        self.assertEqual(new["commands"], old["commands"])
        rows = self.rows(new)
        self.assertFalse([p for p, r in rows.items() if r["choice"] == "OFF"], rows)
        return new, rows

    def test_web_fresh_same_as_v180(self):
        self.web_project()
        new, rows = self.same_as_v180()
        self.assertEqual({r["choice"] for r in rows.values()}, {"ADD"})
        self.assertEqual(rows["types"]["option"], "cook:tsc")
        self.assertTrue(all(op.get("piece") for op in new["ops"]), new["ops"])
        self.assertEqual(new["setupMode"], "recommended")
        self.gate()

    def test_web_layered_same_as_v180(self):
        self.web_project()
        self.write("tsconfig.json", '{\n  "compilerOptions": { "strict": true }\n}\n')
        self.write("eslint.config.js", "export default [\n  { rules: {} },\n];\n")
        self.same_as_v180()

    def test_python_fresh_and_layered_same_as_v180(self):
        self.python_project()
        new, rows = self.same_as_v180()
        self.assertEqual(rows["types"]["option"], "cook:ty")
        shutil.rmtree(self.root)
        self.root.mkdir()
        self.write("main.py", "print('hi')\n")
        new, rows = self.same_as_v180()
        self.assertEqual(new["mode"], "fresh")
        self.gate()


class TestPiecesChoices(PiecesBase):
    def test_off_flags_filter_files_packages_commands_hooks(self):
        self.web_project()
        lock = self.gate("--off", "tests,hook.stop", "--off", "gitignore")
        part = lock["parts"][0]
        self.assertEqual(sorted(part["off"]), ["gitignore", "hook.stop", "tests"])
        self.assertEqual(part["pieces"]["tests"], {"choice": "OFF", "option": "off", "by": "user"})
        self.assertNotIn("test", part["commands"])
        paths = {c["path"] for c in lock["changes"]}
        self.assertNotIn("vitest.config.ts", paths)
        self.assertNotIn(".gitignore", paths)
        self.assertFalse(any(p.startswith("vitest@") for p in lock["install"]["commands"][0].split()))
        code, plan = run_json(self.root, "setup", "--off", "tests,hook.stop")
        hooks = next(op for op in plan["ops"] if op["kind"] == "hooks")
        self.assertEqual(hooks["events"], ["PreToolUse", "PostToolUse"])
        # lint off: hook.post goes with it only while no floor rule is on (it needs lint or floor)
        code, plan = run_json(self.root, "setup", "--off", "lint")
        rows = self.rows(plan)
        self.assertEqual(rows["lint"]["choice"], "OFF")
        self.assertIn(rows["hook.post"]["choice"], ("ADD", "KEEP"))
        self.assertNotIn("lint", plan["commands"])
        self.assertFalse(any(p.startswith(("eslint@", "typescript@")) for p in plan["packages"]))

    def test_floor_rule_off_only_by_exact_name(self):
        self.web_project()
        code, out = run(self.root, "setup", "--off", "floor.no")
        self.assertEqual(code, 2, out)
        self.assertIn("unknown piece 'floor.no'", out)
        prefs = json.dumps({"prefsVersion": 1, "prefs": [
            {"part": "*", "piece": "floor.no-eval", "want": "off", "source": "CLAUDE.md:3", "text": "no floor"}]})
        code, plan = run_json(self.root, "setup", "--prefs", prefs)
        self.assertEqual(self.rows(plan)["floor.no-eval"]["choice"], "ADD")  # D1: a pref can't
        lock = self.gate("--off", ".:floor.no-eval")
        part = lock["parts"][0]
        self.assertEqual(part["pieces"]["floor.no-eval"]["by"], "user")
        self.assertFalse(any(c["path"].endswith("floor/rules/no-eval.yml") for c in lock["changes"]))
        self.assertTrue(any(c["path"].endswith("floor/rules/eval.yml") or "javascript-url" in c["path"]
                            for c in lock["changes"]))
        run(self.root, "setup", "--no-install", "--apply", "--off", ".:floor.no-eval")
        code, out = run(self.root, "status")
        self.assertIn("the repo root: 1 security rule off by you — floor.no-eval", out)
        code, st = run_json(self.root, "status")
        self.assertEqual(st["parts"][0]["off"], ["floor.no-eval"])

    def test_prefs(self):
        self.web_project()
        prefs = {"prefsVersion": 1, "prefs": [
            {"part": "*", "piece": "tests", "want": "off", "source": "CLAUDE.md:12", "text": "never run tests"}]}
        f = self.tmp / "prefs.json"
        f.write_text(json.dumps(prefs))
        code, plan = run_json(self.root, "setup", "--prefs", str(f))
        self.assertEqual(code, 0, plan)
        row = self.rows(plan)["tests"]
        self.assertEqual((row["choice"], row["by"]), ("OFF", "pref"))
        self.assertIn('CLAUDE.md:12 "never run tests"', row["why"])
        self.assertNotIn("vitest.config.ts", plan["paths"])
        code, out = run(self.root, "setup", "--prefs", '{"prefsVersion": 2}')
        self.assertEqual(code, 2)

    def test_use_cook_override_and_remove_restores(self):
        self.web_project()
        orig = '{\n  "compilerOptions": { "strict": false }\n}\n'
        self.write("tsconfig.json", orig)
        self.commit()
        code, plan = run_json(self.root, "setup", "--no-install")
        diffs = plan["differences"]["."]["ask"]
        key = next(d["diffKey"] for d in diffs if d["diffKey"].endswith("#strict"))
        self.assertEqual(key, "tsconfig.json#strict")
        code, out = run(self.root, "setup", "--no-install", "--use-cook", key)
        self.assertIn("Use cook's setting", out)
        self.assertIn(f"tsconfig.json: strict: false -> true ({key})", out)
        code, plan = run_json(self.root, "setup", "--no-install", "--use-cook", key)
        code, _ = run(self.root, "setup", "--no-install", "--apply", "--use-cook", key)
        self.assertEqual(code, 0)
        self.assertEqual(changed_paths(self.root), set(plan["paths"]))
        text = (self.root / "tsconfig.json").read_text()
        self.assertIn('"strict": true', text)
        part = self.lock()["parts"][0]
        self.assertEqual([o["diffKey"] for o in part["overrides"]], [key])
        code, out = run(self.root, "status")
        self.assertIn(f"using cook's value (yours comes back on remove): {key}", out)
        code, st = run_json(self.root, "status", "--differences")
        self.assertTrue(any(d["diffKey"] == key and d["usingCook"] for d in st["differences"]))
        # edited since setup: the override still comes out by its undo record
        p = self.root / "tsconfig.json"
        p.write_text(p.read_text() + "// mine\n")
        code, out = run_json(self.root, "remove", "--apply")
        self.assertEqual(code, 0, out)
        self.assertEqual((self.root / "tsconfig.json").read_text(),
                         '{\n  "compilerOptions": { "strict": false }\n}\n// mine\n')

    def test_use_cook_override_remove_unedited(self):
        self.web_project()
        self.write("tsconfig.json", '{\n  "compilerOptions": { "strict": false }\n}\n')
        lock = self.gate("--use-cook", "tsconfig.json#strict")
        self.assertEqual(lock["parts"][0]["overrides"][0]["diffKey"], "tsconfig.json#strict")

    def test_choices_file_valid_and_invalid(self):
        self.web_project()
        good = {"choicesVersion": 1, "mode": "custom",
                "parts": {".": {"start": "web", "rest": "blank",
                                "pieces": {"types": "cook:tsc", "floor.no-eval": "on", "hook.pre": "on",
                                           "hook.stop": "on"}}}}
        f = self.tmp / "choices.json"
        f.write_text(json.dumps(good))
        code, plan = run_json(self.root, "setup", "--choices", str(f))
        self.assertEqual(code, 0, plan)
        rows = self.rows(plan)
        self.assertEqual(rows["types"]["choice"], "ADD")
        self.assertEqual(rows["lint"]["choice"], "OFF")
        self.assertEqual(plan["setupMode"], "custom")
        self.assertIn("tsconfig.json", plan["paths"])
        self.assertNotIn("eslint.config.js", plan["paths"])
        lock = self.gate("--choices", str(f))
        self.assertEqual(lock["parts"][0]["setupMode"], "custom")
        bad = {"choicesVersion": 1, "parts": {"nowhere": "skip", ".": {
            "pieces": {"lint": "biome", "warp": "on", "types": "other"}, "rest": "maybe"}},
               "useCook": ["no#such"]}
        f.write_text(json.dumps(bad))
        code, out = run(self.root, "setup", "--choices", str(f))
        self.assertEqual(code, 2, out)
        for want in ("unknown part 'nowhere'", "unknown option 'biome' for lint", "unknown piece 'warp'",
                     "types is 'other' but other.types.command is missing", "rest must be",
                     "unknown difference 'no#such'"):
            self.assertIn(want, out)
        f.write_text("{not json")
        code, out = run(self.root, "setup", "--choices", str(f))
        self.assertEqual(code, 2)
        self.assertIn("bad JSON", out)
        self.assertEqual(porcelain(self.root), [])

    def test_custom_menu_json(self):
        self.web_project()
        self.commit()
        code, data = run_json(self.root, "setup", "--custom", "--menu")
        self.assertEqual((code, data["status"]), (0, "menu"))
        menu = data["menu"]
        self.assertEqual(menu["menuVersion"], 1)
        self.assertEqual(Path(menu["repo"]).resolve(), self.root.resolve())
        part = menu["parts"][0]
        self.assertEqual(part["recommended"]["start"], "web")
        self.assertIn("blank", [s["id"] for s in part["starts"]])
        self.assertTrue(menu["rounds"])
        self.assertTrue(all(len(r["pieces"]) <= 4 for r in menu["rounds"]))
        code, out = run(self.root, "setup", "--custom")
        self.assertIn("--choices", out)
        self.assertEqual(porcelain(self.root), [])
        # on a set-up repo the menu comes back with the current choices filled in
        run(self.root, "setup", "--no-install", "--apply", "--off", "hook.stop")
        code, data = run_json(self.root, "setup", "--custom", "--menu")
        self.assertEqual(data["status"], "menu")
        self.assertEqual(data["menu"]["parts"][0]["current"]["off"], ["hook.stop"])

    def test_hybrid_own_mypy_and_biome(self):
        self.fake_tool("mypy")
        self.python_project("\n[tool.mypy]\nstrict = true\n")
        code, plan = run_json(self.root, "setup")
        self.assertEqual(code, 0, plan)
        rows = self.rows(plan)
        self.assertEqual(plan["rows"]["parts"][0]["start"], "hybrid")
        self.assertEqual((rows["types"]["choice"], rows["types"]["option"]), ("KEEP", "yours:mypy"))
        self.assertEqual(plan["commands"]["typecheck"], "mypy .")
        self.assertFalse(any(p.startswith("ty") and not p.startswith("typ") for p in plan["packages"]))
        lock = self.gate()
        self.assertEqual(lock["parts"][0]["origin"]["typecheck"], "yours")
        self.assertEqual(lock["parts"][0]["origin"]["floor"], "cook")
        # web: own Biome through a package.json script, run as-is (L3 origin)
        shutil.rmtree(self.root)
        self.root.mkdir()
        self.fake_tool("biome")
        self.web_project()
        pkg = json.loads((self.root / "package.json").read_text())
        pkg["devDependencies"] = {"@biomejs/biome": "^2.0.0"}
        pkg["scripts"] = {"lint": "biome check ."}
        self.write("package.json", json.dumps(pkg))
        self.write("biome.json", "{}\n")
        code, plan = run_json(self.root, "setup")
        rows = self.rows(plan)
        self.assertEqual(rows["lint"]["choice"], "KEEP")
        self.assertEqual(plan["commands"]["lint"], "npm run lint")
        self.assertIn("settings cook can't read", rows["lint"]["note"])
        lock = self.gate()
        part = lock["parts"][0]
        self.assertEqual((part["origin"]["lint"], part["lintSkipped"]), ("yours", True))

    def test_v1_lock_status_update_remove_upgrade(self):
        self.web_project()
        self.commit()
        run(self.root, "setup", "--no-install", "--apply", "--off", "hook.stop")
        lock = self.lock()
        v2 = ("kind", "setupMode", "start", "pieces", "off", "origin", "guardFiles", "issues", "overrides")
        lock["lockVersion"] = 1
        for k in v2:
            lock["parts"][0].pop(k, None)
        (self.root / ".cook/stack.lock.json").write_text(json.dumps(lock))
        code, st = run_json(self.root, "status")
        self.assertEqual((code, st["lockVersion"], st["parts"][0]["off"]), (0, 1, []))
        code, out = run(self.root, "update")
        self.assertIn("current", out)
        code, out = run(self.root, "update", "--force", "--no-install", "--apply")
        self.assertEqual(code, 0, out)
        new = self.lock()
        self.assertEqual(new["lockVersion"], 2)
        self.assertEqual(new["parts"][0]["setupMode"], "recommended")
        self.assertEqual(new["parts"][0]["off"], [])   # v1 reads as everything on
        run(self.root, "remove", "--apply")
        self.assertEqual(porcelain(self.root), [])

    def test_update_keeps_off_and_overrides(self):
        self.web_project()
        self.write("tsconfig.json", '{\n  "compilerOptions": { "strict": false }\n}\n')
        self.commit()
        run(self.root, "setup", "--no-install", "--apply", "--off", "hook.stop", "--use-cook", "tsconfig.json#strict")
        code, out = run(self.root, "update", "--force", "--no-install")
        self.assertEqual(code, 0, out)
        self.assertIn("off by you (kept across updates)", out)
        code, out = run(self.root, "update", "--force", "--no-install", "--apply")
        self.assertEqual(code, 0, out)
        part = self.lock()["parts"][0]
        self.assertIn("hook.stop", part["off"])
        self.assertEqual([o["diffKey"] for o in part["overrides"]], ["tsconfig.json#strict"])
        self.assertIn('"strict": true', (self.root / "tsconfig.json").read_text())
        s = json.loads((self.root / ".claude/settings.json").read_text())
        self.assertNotIn("Stop", s["hooks"])
        run(self.root, "remove", "--apply")
        self.assertEqual(porcelain(self.root), [])

    def test_status_differences_lists_style_too(self):
        self.web_project()
        self.write("tsconfig.json", '{\n  "compilerOptions": { "strict": false }\n}\n')
        self.commit()
        run(self.root, "setup", "--no-install", "--apply")
        code, out = run(self.root, "status", "--differences")
        self.assertEqual(code, 0, out)
        self.assertIn("Differences between your configs and cook's", out)
        self.assertIn("tsconfig.json#strict - cook can switch it: --use-cook tsconfig.json#strict", out)

    def test_other_command_proved_and_dropped(self):
        self.fake_tool("fakelint", "#!/bin/sh\nexit 0\n")
        self.web_project()
        self.write("src/b.js", "export const b = 2;\n")
        choices = {"choicesVersion": 1, "parts": {".": {"pieces": {"lint": "other"}, "other": {
            "lint": {"command": "fakelint .", "file": "fakelint {file}"}}}}}
        code, plan = run_json(self.root, "setup", "--choices", json.dumps(choices), "--width", "80")
        self.assertEqual(code, 0, plan)
        self.assertEqual((plan["commands"]["lint"], plan["commands"]["lintFile"]), ("fakelint .", "fakelint {file}"))
        self.assertFalse(any(p.startswith("eslint@") for p in plan["packages"]))
        self.assertNotIn("eslint.config.js", plan["paths"])
        lock = self.gate("--choices", json.dumps(choices))
        self.assertEqual(lock["parts"][0]["origin"]["lint"], "other")
        choices["parts"]["."]["other"]["lint"] = {"command": "not-a-real-tool-xyz ."}
        code, plan = run_json(self.root, "setup", "--choices", json.dumps(choices))
        self.assertNotIn("lint", plan["commands"])
        self.assertTrue(any("not-a-real-tool-xyz" in r and "dropped" in r for r in plan["report"]), plan["report"])

    def test_update_with_flags_and_issue_count(self):
        self.web_project()
        self.commit()
        run(self.root, "setup", "--no-install", "--apply")
        code, out = run(self.root, "update", "--off", "tests", "--no-install", "--apply")
        self.assertEqual(code, 0, out)
        part = self.lock()["parts"][0]
        self.assertEqual(part["pieces"]["tests"]["by"], "user")
        self.assertNotIn("test", part["commands"])
        self.assertFalse((self.root / "vitest.config.ts").exists())
        run(self.root, "remove", "--apply")
        self.assertEqual(porcelain(self.root), [])
        # scope 11: after install each cook check runs once; issues counted with the hook's parser
        cmd = "printf 'app.py:3:1: S608 Possible SQL injection\\napp.py:9:1: S608 Possible SQL injection\\n'; exit 1"
        got = cook_stack.count_after_apply(self.root, ".", {"lint": cmd, "test": "exit 1"}, {"lint": "cook"})
        self.assertEqual(got["lint"]["total"], 2)
        self.assertEqual(got["lint"]["source"], "apply")
        self.assertNotIn("tests", got)
        self.assertEqual(cook_stack.count_after_apply(self.root, ".", {"lint": cmd}, {"lint": "yours"}), {})
        line = cook_stack.issue_line({".": got})
        self.assertIn("cook's checks found 2 issues", line[0])


class TestPiecesParts(PiecesBase):
    """Several parts with the real detector: mobile, React Native, new parts."""

    def test_dart_and_swiftpm_parts_real_tools(self):
        if not (shutil.which("dart") and shutil.which("swift")):
            self.skipTest("dart and swift are needed")
        self.write("dartpkg/pubspec.yaml", "name: demo\nenvironment:\n  sdk: ^3.5.0\n")
        self.write("dartpkg/lib/demo.dart", "int add(int a, int b) => a + b;\n")
        self.write("swiftpkg/Package.swift", '// swift-tools-version:6.0\nimport PackageDescription\n'
                   'let package = Package(name: "Demo", targets: [.target(name: "Demo")])\n')
        self.write("swiftpkg/Sources/Demo/Demo.swift", "public func add(_ a: Int, _ b: Int) -> Int { a + b }\n")
        self.write(".gitignore", ".build/\n.swiftpm/\n.dart_tool/\n")
        self.commit()
        code, plan = run_json(self.root, "setup", "--no-install")
        self.assertEqual(code, 0, plan)
        dart = next(p for p in plan["parts"] if p["root"] == "dartpkg")
        swift = next(p for p in plan["parts"] if p["root"] == "swiftpkg")
        self.assertEqual((dart["source"], dart["kind"]), ("custom", "dart"))
        self.assertEqual(dart["commands"]["lint"], "dart analyze")
        self.assertEqual((swift["source"], swift["kind"]), ("custom", "swift"))
        self.assertEqual(swift["commands"]["typecheck"], "swift build")
        rows = self.rows(plan, "swiftpkg")
        self.assertEqual(rows["kit.swift-warnings-as-errors"]["choice"], "ASK")
        self.assertEqual(rows["kit.swiftlint"]["choice"], "ADD")
        self.assertEqual(rows["hook.post"]["choice"], "ADD")   # the SwiftLint kit brings the per-file check
        self.assertIn("swiftpkg/.swiftlint.yml", plan["paths"])
        self.assertIn("dartpkg/analysis_options.yaml", plan["paths"])
        code, out = run(self.root, "setup", "--no-install", "--apply")
        self.assertEqual(code, 0, out)
        self.assertEqual(changed_paths(self.root), set(plan["paths"]))
        lock = self.lock()
        sw = next(p for p in lock["parts"] if p["root"] == "swiftpkg")
        self.assertEqual(sw["kind"], "swift")
        self.assertEqual(sw["origin"].get("lintFile"), "cook" if shutil.which("swiftlint") else None)
        self.assertIn("kit.swift-warnings-as-errors", sw["off"])   # unanswered ASK: not applied
        sj = json.loads((self.root / ".cook/stacks/swiftpkg/stack.json").read_text())
        self.assertEqual(sj["kind"], "swift")
        self.assertNotIn("offered", sj)
        self.assertNotIn("leftovers", sj)
        self.assertNotIn("candidates", sj)
        run(self.root, "remove", "--apply")
        self.assertEqual(porcelain(self.root), [])

    def test_other_ui_frameworks_never_web(self):
        """v1.12.2: vite alone also marks Vue and others; the web stack is React's."""
        stacks = cook_stack.load_stacks()
        for deps, want in (({"vue": "3", "vite": "8"}, []), ({"svelte": "5", "vite": "8"}, []),
                           ({"solid-js": "1", "vite": "8"}, []), ({"vite": "8"}, ["web"]),
                           ({"react": "19", "vite": "8"}, ["web"]),
                           ({"react": "19", "vue": "3", "vite": "8"}, ["web"]),
                           ({"astro": "6", "react": "19"}, ["web"])):
            self.write("package.json", json.dumps({"name": "a", "dependencies": deps}))
            self.assertEqual(cook_stack.detect_stacks(self.root, stacks), want, deps)

    def test_vue_project_uses_its_own_tools(self):
        self.fake_tool("eslint", "#!/bin/sh\nexit 0\n")
        pkg = {"name": "app", "private": True, "dependencies": {"vue": "^3.5.0"},
               "devDependencies": {"vite": "^8.0.0"}, "scripts": {"lint": "eslint ."}}
        self.write("package.json", json.dumps(pkg, indent=2) + "\n")
        self.write("package-lock.json", "{}\n")
        self.write("src/App.vue", "<template><p>hi</p></template>\n")
        self.commit()
        code, plan = run_json(self.root, "setup", "--no-install")
        self.assertEqual(code, 0, plan)
        self.assertEqual([p["source"] for p in plan["parts"]], ["custom"])
        self.assertNotIn("react", json.dumps(plan["parts"][0].get("install") or ""))

    def test_vue_files_and_vue_tsc_detected(self):
        """v1.14.0: .vue joins the edit check only when the project's tools can read it."""
        import cook_detect
        for dev, tsconfig, check, vue in (
                ({"vue-tsc": "3", "typescript": "6", "eslint": "9", "eslint-plugin-vue": "10"}, "{}", "vue-tsc --noEmit", True),
                ({"vue-tsc": "3", "typescript": "6"}, '{"files": [], "references": [{"path": "./a.json"}]}', "vue-tsc --build", True),
                ({"typescript": "6", "eslint": "9"}, "{}", "tsc --noEmit", False)):
            self.write("package.json", json.dumps({"dependencies": {"vue": "3"}, "devDependencies": dev}))
            self.write("tsconfig.json", tsconfig)
            out = cook_detect.detect(self.root, ".")
            self.assertEqual(out["commands"]["typecheck"], check)
            self.assertEqual("**/*.vue" in out["fileGlobs"], vue, dev)

    def test_vue_project_without_tools_is_not_sent_to_web(self):
        self.write("package.json", '{"name": "a", "dependencies": {"vue": "3", "vite": "8"}}')
        self.commit()
        code, out = run_json(self.root, "setup", "--no-install")
        self.assertNotEqual(code, 0)
        self.assertIn("built for React", json.dumps(out))
        self.assertNotIn("--stack", json.dumps(out))

    def test_react_native_part_never_web(self):
        self.fake_tool("eslint", "#!/bin/sh\nexit 0\n")
        pkg = {"name": "app", "private": True, "dependencies": {"react": "^19.0.0", "react-native": "^0.80.0"},
               "scripts": {"lint": "eslint ."}}
        self.write("mobile/package.json", json.dumps(pkg, indent=2) + "\n")
        self.write("mobile/package-lock.json", "{}\n")
        self.write("mobile/App.tsx", "export const App = () => null;\n")
        self.write("mobile/ios/Podfile", "# pods\n")
        self.write("api/pyproject.toml", '[project]\nname = "api"\nversion = "0.1.0"\n')
        self.write("api/app.py", "print('hi')\n")
        self.commit()
        code, plan = run_json(self.root, "setup", "--no-install")
        self.assertEqual(code, 0, plan)
        mob = next(p for p in plan["parts"] if p["root"] == "mobile")
        self.assertEqual((mob["source"], mob["kind"]), ("custom", "react-native"))
        self.assertNotIn("stack", [p.get("stack") for p in plan["parts"] if p["root"] == "mobile" and
                                   p.get("source") == "cook"])
        self.assertFalse(any(p.startswith("mobile/ios") for p in plan["paths"]))
        self.assertFalse(any("install" in json.dumps(mob)
                             for _ in [0] if mob.get("install")))
        lock = self.gate()
        m = next(p for p in lock["parts"] if p["root"] == "mobile")
        self.assertEqual((m["source"], m["kind"], m["commands"]["lint"]), ("custom", "react-native", "npm run lint"))
        self.assertIn("package.json", m["protectedFiles"])   # L5: its checks rely on package.json scripts

    def test_update_offers_new_part(self):
        self.web_project()
        self.commit()
        run(self.root, "setup", "--no-install", "--apply")
        self.write("tools/pyproject.toml", '[project]\nname = "t"\nversion = "0.1.0"\n')
        self.write("tools/t.py", "print('t')\n")
        git(self.root, "add", "tools")
        git(self.root, "-c", "user.email=t@t", "-c", "user.name=t", "commit", "-qm", "tools")
        code, out = run(self.root, "update")
        self.assertEqual(code, 0, out)
        self.assertIn("New part found: tools/ (python) - not set up", out)
        self.assertIn("update --part tools=python|custom", out)
        self.assertIn("tools/  (python)", out)
        self.assertEqual(len(self.lock()["parts"]), 1)   # nothing set up without a yes
        code, out = run(self.root, "update", "--part", "tools=python", "--no-install", "--apply")
        self.assertEqual(code, 0, out)
        self.assertEqual(sorted(p["root"] for p in self.lock()["parts"]), [".", "tools"])
        run(self.root, "remove", "--apply")
        self.assertEqual(porcelain(self.root), [])

    def test_override_in_a_sub_part(self):
        self.write("frontend/package.json", json.dumps({"name": "fe", "private": True,
                                                         "dependencies": {"react": "^19.0.0"}}) + "\n")
        self.write("frontend/package-lock.json", "{}\n")
        self.write("frontend/tsconfig.json", '{\n  "compilerOptions": { "strict": false }\n}\n')
        self.write("api/pyproject.toml", '[project]\nname = "api"\nversion = "0.1.0"\n')
        self.write("api/app.py", "print('hi')\n")
        lock = self.gate("--use-cook", "tsconfig.json#strict", "--off", "api:hook.stop")
        fe = next(p for p in lock["parts"] if p["root"] == "frontend")
        self.assertEqual((fe["overrides"][0]["path"], fe["overrides"][0]["partRoot"]),
                         ("frontend/tsconfig.json", "frontend"))
        api = next(p for p in lock["parts"] if p["root"] == "api")
        self.assertEqual(api["off"], ["hook.stop"])
        self.assertEqual(fe["off"], [])


@unittest.skipUnless(os.environ.get("COOK_NET_TESTS") == "1", "network: set COOK_NET_TESTS=1")
class TestRealInstall(Base):
    def test_npm_install_end_to_end(self):
        cook_stack.load_layer = self._orig_layer
        self.write("package.json", json.dumps({"name": "app", "private": True,
                                               "dependencies": {"react": "^19.3.0"}}, indent=2) + "\n")
        self.write("src/a.ts", "export const a = 1;\n")
        self.commit()
        t0 = time.monotonic()
        code, out = run_json(self.root, "setup", "--pm", "npm", "--apply")
        took = time.monotonic() - t0
        print(f"\n  real npm setup took {took:.1f}s (install {out.get('installSeconds')}s)", file=sys.stderr)
        self.assertEqual(code, 0, out)
        self.assertTrue((self.root / "node_modules/.bin/eslint").exists())
        self.assertTrue((self.root / "node_modules/.bin/ast-grep").exists())
        lock = json.loads((self.root / ".cook/stack.lock.json").read_text())
        self.assertTrue(lock["packagesAdded"])
        self.assertEqual(changed_paths(self.root), set(out["paths"]) - {"node_modules"})
        code, _ = run(self.root, "remove", "--apply")
        self.assertEqual(porcelain(self.root), [])
        self.assertFalse((self.root / "node_modules").exists())


if __name__ == "__main__":
    unittest.main(verbosity=1)
