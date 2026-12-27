#!/usr/bin/env python3
"""Tests for scripts/cook_layer.py (v1.7.0 Phase 3, v1.9.0 differences).

Round trips on realistic project configs: plan -> apply -> revert gives back the
exact original bytes. Plus detection (Biome, flake8, legacy ESLint), manual-step
reporting for shapes cook does not edit, looser-than-cook findings, and the
edited-since-apply undo path. v1.9.0: structured differences with severity,
use_cook edits for tsconfig / Ruff / ESLint, and override round trips.

Run: python3 tests/test_cook_layer.py
Real-tool checks (tsc / eslint / ruff accept the layered config; needs network):
  COOK_NET_TESTS=1 python3 tests/test_cook_layer.py
"""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import tempfile
import tomllib
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "scripts"))
import cook_layer as L  # noqa: E402

WEB = REPO / "stacks" / "web"
PY = REPO / "stacks" / "python"
WEB_M = json.loads((WEB / "stack.json").read_text())
PY_M = json.loads((PY / "stack.json").read_text())

VITE_TSCONFIG = """{
  "files": [],
  "references": [
    { "path": "./tsconfig.app.json" },
    { "path": "./tsconfig.node.json" }
  ]
}
"""
VITE_TSCONFIG_APP = """{
  "compilerOptions": {
    "tsBuildInfoFile": "./node_modules/.tmp/tsconfig.app.tsbuildinfo",
    "target": "ES2022",
    "useDefineForClassFields": true,
    "lib": ["ES2022", "DOM", "DOM.Iterable"],
    "module": "ESNext",
    "types": ["vite/client"],
    "skipLibCheck": true,

    /* Bundler mode */
    "moduleResolution": "bundler",
    "allowImportingTsExtensions": true,
    "verbatimModuleSyntax": true,
    "moduleDetection": "force",
    "noEmit": true,
    "jsx": "react-jsx",

    /* Linting */
    "strict": true,
    "noUnusedLocals": false,
    "noUnusedParameters": true,
    "erasableSyntaxOnly": true,
    "noFallthroughCasesInSwitch": true,
    "noUncheckedSideEffectImports": true,
  },
  "include": ["src"]
}
"""
VITE_TSCONFIG_NODE = """{
  "compilerOptions": {
    "tsBuildInfoFile": "./node_modules/.tmp/tsconfig.node.tsbuildinfo",
    "target": "ES2023",
    "lib": ["ES2023"],
    "module": "ESNext",
    "types": ["node"],
    "skipLibCheck": true,
    "moduleResolution": "bundler",
    "allowImportingTsExtensions": true,
    "verbatimModuleSyntax": true,
    "moduleDetection": "force",
    "noEmit": true,
    "strict": true
  },
  "include": ["vite.config.ts"]
}
"""
VITE_ESLINT = """import js from '@eslint/js'
import globals from 'globals'
import reactHooks from 'eslint-plugin-react-hooks'
import reactRefresh from 'eslint-plugin-react-refresh'
import tseslint from 'typescript-eslint'
import { defineConfig, globalIgnores } from 'eslint/config'

export default defineConfig([
  globalIgnores(['dist']),
  {
    files: ['**/*.{ts,tsx}'],
    extends: [
      js.configs.recommended,
      tseslint.configs.recommended,
      reactHooks.configs.flat.recommended,
      reactRefresh.configs.vite,
    ],
    languageOptions: {
      ecmaVersion: 2020,
      globals: globals.browser,
    },
    rules: {
      '@typescript-eslint/no-explicit-any': 'off',
    },
  },
])
"""
ARRAY_ESLINT = """// @ts-check
import js from "@eslint/js";
import {
  configs as tsConfigs,
} from "typescript-eslint";

export default [
  js.configs.recommended,
  ...tsConfigs.recommended,
];
"""
TSESLINT_ESLINT = """import tseslint from 'typescript-eslint';

export default tseslint.config(
  tseslint.configs.recommended,
  { rules: { 'no-console': 0 } },
);
"""
VAR_ESLINT = """import js from '@eslint/js';

const config = [js.configs.recommended];

export default config;
"""
UNKNOWN_ESLINT = """import antfu from '@antfu/eslint-config';

export default antfu({ react: true });
"""
PLAIN_TSCONFIG = """// project tsconfig
{
  // compiler
  "extends": "@tsconfig/strictest/tsconfig.json",
  "compilerOptions": { "strict": false, "noImplicitAny": false, },
  "include": ["src"],
}
"""
PY_WITH_RUFF = """[project]
name = "svc"
version = "0.1.0"
requires-python = ">=3.14"
dependencies = ["fastapi>=0.120", "pyjwt"]

[tool.ruff]  # ruff settings
line-length = 100

[tool.ruff.lint]
select = ["E", "F"]
ignore = ["S101", "B008"]
"""
PY_SUBTABLE_ONLY = """[project]
name = "svc"
version = "0.1.0"

[tool.ruff.lint]
extend-ignore = ["ANN"]"""
PY_NO_RUFF = """[project]
name = "svc"
version = "0.1.0"
requires-python = ">=3.14"
dependencies = []

[tool.pytest.ini_options]
testpaths = ["tests"]
"""


def write(root: Path, files: dict[str, str]) -> None:
    for name, text in files.items():
        p = root / name
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(text.encode("utf-8"))


def snapshot(root: Path) -> dict[str, bytes]:
    return {p.relative_to(root).as_posix(): p.read_bytes()
            for p in sorted(root.rglob("*")) if p.is_file() and ".cook" not in p.parts}


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="cook-layer-"))

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def roundtrip(self, files, stack="web"):
        write(self.tmp, files)
        before = snapshot(self.tmp)
        sdir, man = (WEB, WEB_M) if stack == "web" else (PY, PY_M)
        lp = L.plan(self.tmp, sdir, man)
        self.assertEqual(snapshot(self.tmp), before, "plan must not write")
        changes = L.apply(self.tmp, lp)
        after = snapshot(self.tmp)
        for c in reversed(changes):
            self.assertIsNone(L.revert(self.tmp, c), c["path"])
        self.assertEqual(snapshot(self.tmp), before, "revert must restore exact bytes")
        return lp, changes, after


class WebLayering(Base):
    def test_vite_solution_tsconfig_and_eslint(self):
        lp, changes, after = self.roundtrip({
            "package.json": '{"type": "module", "scripts": {"lint": "eslint ."}}',
            "tsconfig.json": VITE_TSCONFIG, "tsconfig.app.json": VITE_TSCONFIG_APP,
            "tsconfig.node.json": VITE_TSCONFIG_NODE, "eslint.config.js": VITE_ESLINT})
        self.assertEqual(lp.mode, "layered")
        self.assertFalse(lp.lint_skipped)
        layered = {c["path"] for c in changes if c["action"] == "layered"}
        self.assertEqual(layered, {"tsconfig.app.json", "eslint.config.js"})
        app = after["tsconfig.app.json"].decode()
        self.assertIn('{\n  "extends": "./.cook/web/tsconfig.base.json",\n  "compilerOptions"', app)
        self.assertIn("/* Bundler mode */", app)
        es = after["eslint.config.js"].decode()
        self.assertIn("import { defineConfig, globalIgnores } from 'eslint/config'\n"
                      "import cook from './.cook/web/eslint.base.mjs'\n", es)
        self.assertIn("defineConfig([\n  ...cook,\n  globalIgnores", es)
        self.assertEqual(lp.commands["typecheck"], "tsc -b")
        self.assertIn(".cook/web/floor/sgconfig.yml", lp.commands["floor"])
        rep = "\n".join(lp.report)
        self.assertIn("tsconfig.node.json", rep)
        self.assertIn("noUnusedLocals", rep)
        self.assertIn("@typescript-eslint/no-explicit-any", rep)
        self.assertIn(".cook/web/tsconfig.base.json", {c["path"] for c in changes})

    def test_plain_array_double_quotes_multiline_import(self):
        lp, _, after = self.roundtrip({"eslint.config.mjs": ARRAY_ESLINT})
        es = after["eslint.config.mjs"].decode()
        self.assertIn('} from "typescript-eslint";\nimport cook from "./.cook/web/eslint.base.mjs";\n', es)
        self.assertIn("export default [\n  ...cook,\n  js.configs", es)

    def test_tseslint_config_call(self):
        lp, _, after = self.roundtrip({"eslint.config.ts": TSESLINT_ESLINT})
        self.assertIn("tseslint.config(\n  ...cook,\n  tseslint.configs", after["eslint.config.ts"].decode())
        self.assertIn("no-console", "\n".join(lp.report))

    def test_exported_variable(self):
        _, _, after = self.roundtrip({"eslint.config.js": VAR_ESLINT})
        self.assertIn("const config = [...cook, js.configs.recommended];", after["eslint.config.js"].decode())

    def test_unknown_shape_is_not_edited(self):
        lp, changes, _ = self.roundtrip({"eslint.config.js": UNKNOWN_ESLINT})
        self.assertNotIn("eslint.config.js", {c["path"] for c in changes})
        rep = "\n".join(lp.report)
        self.assertIn("Manual step", rep)
        self.assertIn("import cook from './.cook/web/eslint.base.mjs'", rep)

    def test_cjs_is_not_edited(self):
        lp, changes, _ = self.roundtrip({"eslint.config.cjs": "module.exports = [];\n"})
        self.assertNotIn("eslint.config.cjs", {c["path"] for c in changes})
        self.assertIn("Manual step", "\n".join(lp.report))

    def test_plain_tsconfig_string_extends_comments_trailing_commas(self):
        lp, changes, after = self.roundtrip({"tsconfig.json": PLAIN_TSCONFIG, "eslint.config.js": VITE_ESLINT})
        ts = after["tsconfig.json"].decode()
        self.assertIn('"extends": ["./.cook/web/tsconfig.base.json", "@tsconfig/strictest/tsconfig.json"]', ts)
        self.assertEqual(lp.commands["typecheck"], "tsc --noEmit")
        rep = "\n".join(lp.report)
        self.assertIn("strict", rep)
        self.assertIn("noImplicitAny", rep)
        self.assertIn("@tsconfig/strictest", rep)

    def test_tsconfig_array_extends_and_empty_object(self):
        for text, want in (('{"extends": ["a.json"]}', '["./.cook/web/tsconfig.base.json", "a.json"]'),
                           ('{"extends": []}', '["./.cook/web/tsconfig.base.json"]'),
                           ("{}", '{"extends": "./.cook/web/tsconfig.base.json"}'),
                           ('{"include": ["src"]}', '{"extends": "./.cook/web/tsconfig.base.json", "include"')):
            after, _, _ = L.edit_tsconfig(text, "./.cook/web/tsconfig.base.json")
            self.assertIn(want, after)
            L.parse_jsonc(after)

    def test_crlf_preserved(self):
        text = VITE_TSCONFIG_APP.replace("\n", "\r\n")
        _, _, after = self.roundtrip({"tsconfig.json": text, "eslint.config.js": VITE_ESLINT.replace("\n", "\r\n")})
        self.assertIn('{\r\n  "extends"', after["tsconfig.json"].decode())
        self.assertIn("'eslint/config'\r\nimport cook", after["eslint.config.js"].decode())

    def test_idempotent(self):
        write(self.tmp, {"tsconfig.json": VITE_TSCONFIG_APP, "eslint.config.js": VITE_ESLINT})
        L.apply(self.tmp, L.plan(self.tmp, WEB, WEB_M))
        again = L.plan(self.tmp, WEB, WEB_M)
        self.assertEqual([a for a in again.actions if a["action"] == "layered"], [])

    def test_biome_skips_lint(self):
        lp, changes, _ = self.roundtrip({
            "package.json": '{"scripts": {"lint": "biome check ."}}', "pnpm-lock.yaml": "",
            "biome.json": "{}", "tsconfig.json": VITE_TSCONFIG_APP})
        self.assertTrue(lp.lint_skipped)
        self.assertEqual(lp.commands["lint"], "pnpm run lint")
        self.assertEqual(lp.commands["lintFile"], "biome lint {file}")
        self.assertIn("typecheck", lp.commands)
        self.assertIn("floor", lp.commands)
        self.assertNotIn(".cook/web/eslint.base.mjs", {c["path"] for c in changes})

    def test_legacy_eslintrc_skips_lint(self):
        lp, changes, _ = self.roundtrip({".eslintrc.json": "{}", "tsconfig.json": "{}"})
        self.assertTrue(lp.lint_skipped)
        self.assertNotIn("lintFile", lp.commands)
        self.assertIn("legacy ESLint", "\n".join(lp.report))

    def test_ts_without_linter_gets_cook_only_config(self):
        lp, changes, after = self.roundtrip({"tsconfig.json": "{}", "package.json": "{}"})
        self.assertIn("eslint.config.mjs", after)
        self.assertIn("...cook,", after["eslint.config.mjs"].decode())

    def test_vite_config_only_is_layered_and_keeps_vite(self):
        for name in ("vite.config.ts", "vite.config.js", "vite.config.mjs", "vite.config.mts"):
            with self.subTest(name=name):
                shutil.rmtree(self.tmp); self.tmp.mkdir()
                lp, changes, after = self.roundtrip({"package.json": '{"type": "module"}',
                                                     name: "export default {};\n"})
                self.assertEqual(lp.mode, "layered")
                self.assertIn("vitest.config.ts", lp.skip_files)
                self.assertIn("tsconfig.json", lp.skip_files)
                rep = "\n".join(lp.report)
                self.assertIn(f"Kept the project's {name}", rep)
                self.assertIn("vitest config", rep)               # what cook would have set
                self.assertNotIn("typecheck", lp.commands)
                self.assertIn("floor", lp.commands)

    def test_package_json_vitest_or_jest_key_is_layered(self):
        for key in ("vitest", "jest"):
            with self.subTest(key=key):
                shutil.rmtree(self.tmp); self.tmp.mkdir()
                lp, _, _ = self.roundtrip({"package.json": json.dumps({key: {}})})
                self.assertEqual(lp.mode, "layered")
                self.assertIn("vitest.config.ts", lp.skip_files)

    def test_package_json_eslintconfig_is_layered_lint_skipped(self):
        lp, _, _ = self.roundtrip({"package.json": '{"eslintConfig": {"extends": "react-app"}}'})
        self.assertEqual(lp.mode, "layered")
        self.assertTrue(lp.lint_skipped)

    def test_tsconfig_app_without_tsconfig_json(self):
        lp, changes, after = self.roundtrip({"tsconfig.app.json": VITE_TSCONFIG_APP,
                                             "tsconfig.node.json": VITE_TSCONFIG_NODE})
        self.assertEqual(lp.mode, "layered")
        self.assertEqual({c["path"] for c in changes if c["action"] == "layered"}, {"tsconfig.app.json"})
        self.assertIn('"extends": "./.cook/web/tsconfig.base.json"', after["tsconfig.app.json"].decode())
        self.assertEqual(lp.commands["typecheck"], "tsc --noEmit -p tsconfig.app.json")

    def test_fresh_when_nothing_exists(self):
        write(self.tmp, {"package.json": '{"dependencies": {"react": "19"}}'})
        lp = L.plan(self.tmp, WEB, WEB_M)
        self.assertEqual((lp.mode, lp.actions), ("fresh", []))
        self.assertIn("floor", lp.commands)

    def test_apply_refuses_when_file_changed_after_plan(self):
        write(self.tmp, {"tsconfig.json": VITE_TSCONFIG_APP})
        lp = L.plan(self.tmp, WEB, WEB_M)
        (self.tmp / "tsconfig.json").write_text(VITE_TSCONFIG_APP + "\n")
        with self.assertRaises(L.LayerError):
            L.apply(self.tmp, lp)
        self.assertFalse((self.tmp / ".cook").exists())

    def test_revert_after_user_edit_strips_cook_lines(self):
        write(self.tmp, {"eslint.config.js": VITE_ESLINT, "tsconfig.json": VITE_TSCONFIG_APP})
        changes = L.apply(self.tmp, L.plan(self.tmp, WEB, WEB_M))
        es = self.tmp / "eslint.config.js"
        es.write_text(es.read_text() + "// user edit\n")
        c = next(c for c in changes if c["path"] == "eslint.config.js")
        self.assertIsNone(L.revert(self.tmp, c))
        self.assertEqual(es.read_text(), VITE_ESLINT + "// user edit\n")
        # cook's line removed by the user too: warn, leave the file
        ts = self.tmp / "tsconfig.json"
        ts.write_text(VITE_TSCONFIG_APP)
        c = next(c for c in changes if c["path"] == "tsconfig.json")
        self.assertIn("left as it is", L.revert(self.tmp, c))


class PythonLayering(Base):
    def test_pyproject_with_tool_ruff(self):
        lp, changes, after = self.roundtrip({"pyproject.toml": PY_WITH_RUFF}, "python")
        text = after["pyproject.toml"].decode()
        self.assertIn('[tool.ruff]  # ruff settings\nextend = ".cook/python/ruff.toml"\nline-length = 100', text)
        self.assertEqual(tomllib.loads(text)["tool"]["ruff"]["extend"], ".cook/python/ruff.toml")
        rep = "\n".join(lp.report)
        self.assertIn("`select`", rep)
        self.assertIn("S101, B008", rep)
        self.assertIn("fastapi>=0.166", rep)
        self.assertIn("pyjwt>=2.15", rep)
        self.assertEqual(lp.commands["lint"], "uv run ruff check .")
        self.assertEqual(lp.commands["floor"], "uv run ast-grep scan -c .cook/python/floor/sgconfig.yml")

    def test_pyproject_without_ruff(self):
        lp, _, after = self.roundtrip({"pyproject.toml": PY_NO_RUFF}, "python")
        text = after["pyproject.toml"].decode()
        self.assertTrue(text.endswith('\n[tool.ruff]\nextend = ".cook/python/ruff.toml"\n'))
        self.assertFalse(lp.lint_skipped)

    def test_pyproject_subtable_only_no_trailing_newline(self):
        _, _, after = self.roundtrip({"pyproject.toml": PY_SUBTABLE_ONLY}, "python")
        d = tomllib.loads(after["pyproject.toml"].decode())
        self.assertEqual(d["tool"]["ruff"]["extend"], ".cook/python/ruff.toml")
        self.assertEqual(d["tool"]["ruff"]["lint"]["extend-ignore"], ["ANN"])

    def test_ruff_toml_takes_precedence(self):
        lp, changes, after = self.roundtrip({"pyproject.toml": PY_NO_RUFF,
                                             "ruff.toml": "# mine\nline-length = 90\n\n[lint]\nignore = [\"E501\"]\n"},
                                            "python")
        self.assertEqual({c["path"] for c in changes if c["action"] == "layered"}, {"ruff.toml"})
        self.assertEqual(tomllib.loads(after["ruff.toml"].decode())["extend"], ".cook/python/ruff.toml")

    def test_existing_other_extend_is_manual(self):
        lp, changes, _ = self.roundtrip({"pyproject.toml": '[tool.ruff]\nextend = "base.toml"\n'}, "python")
        self.assertNotIn("pyproject.toml", {c["path"] for c in changes})
        self.assertIn("Manual step", "\n".join(lp.report))

    def test_dotted_tool_ruff_is_manual(self):
        lp, changes, _ = self.roundtrip({"pyproject.toml": '[tool]\nruff.line-length = 90\n'}, "python")
        self.assertNotIn("pyproject.toml", {c["path"] for c in changes})
        self.assertIn("Manual step", "\n".join(lp.report))

    def test_flake8_skips_lint(self):
        lp, changes, _ = self.roundtrip({"pyproject.toml": PY_NO_RUFF, ".flake8": "[flake8]\nmax-line-length = 100\n",
                                         "uv.lock": ""}, "python")
        self.assertTrue(lp.lint_skipped)
        self.assertEqual(lp.commands["lint"], "uv run flake8 .")
        self.assertEqual(lp.commands["lintFile"], "uv run flake8 {file}")
        self.assertIn("typecheck", lp.commands)
        self.assertNotIn("pyproject.toml", {c["path"] for c in changes})

    def test_mypy_in_setup_cfg(self):
        lp, _, _ = self.roundtrip({"pyproject.toml": PY_NO_RUFF, "setup.cfg": "[mypy]\nstrict = True\n"}, "python")
        self.assertEqual(lp.commands["typecheck"], "uv run mypy .")

    def test_setup_cfg_flake8_and_mypy(self):
        lp, _, _ = self.roundtrip({"pyproject.toml": PY_NO_RUFF + "\n[tool.mypy]\nstrict = true\n",
                                   "setup.cfg": "[flake8]\nignore = E203\n"}, "python")
        self.assertTrue(lp.lint_skipped)
        self.assertEqual(lp.commands["typecheck"], "uv run mypy .")

    def test_fresh_when_no_pyproject(self):
        write(self.tmp, {"main.py": "print(1)\n"})
        lp = L.plan(self.tmp, PY, PY_M)
        self.assertEqual(lp.mode, "fresh")


class LintConfigFiles(Base):
    """P3: the project's own lint/format configs, listed for protection."""

    def test_web(self):
        write(self.tmp, {".oxlintrc.json": "{}", "biome.jsonc": "{}", ".eslintrc.cjs": "", "prettier.config.mjs": "",
                         ".prettierignore": "", "eslint.config.js": "", "tsconfig.json": "{}"})
        self.assertEqual(L.lint_config_files(self.tmp, False),
                         ["eslint.config.js", ".eslintrc.cjs", "biome.jsonc", ".oxlintrc.json",
                          "prettier.config.mjs", ".prettierignore"])
        self.assertEqual(L.lint_config_files(self.tmp, True), [])

    def test_python(self):
        write(self.tmp, {"ruff.toml": "", ".flake8": "", "pylintrc": "", "mypy.ini": "",
                         "setup.cfg": "[metadata]\n[flake8]\nmax-line-length = 99\n",
                         "tox.ini": "[tox]\n", "pyproject.toml": "[tool.black]\nline-length = 99\n"})
        self.assertEqual(L.lint_config_files(self.tmp, True),
                         ["ruff.toml", ".flake8", "pylintrc", "mypy.ini", "setup.cfg", "pyproject.toml"])

    def test_plain_pyproject_not_listed(self):
        write(self.tmp, {"pyproject.toml": "[project]\nname = \"x\"\n"})
        self.assertEqual(L.lint_config_files(self.tmp, True), [])


PY_LOOSE = """[project]
name = "x"

[tool.ruff]
line-length = 100
extend-ignore = ["B008"]

[tool.ruff.lint]
ignore = [
  "S608",   # we build SQL by hand
  "E501",
  "F401", "ANN001",
]

[tool.black]
line-length = 100
"""
TS_LOOSE = """{
  // app
  "compilerOptions": {
    "strict": false,
    "noUnusedLocals": false,
    "noUncheckedIndexedAccess": false,
  },
}
"""
ESLINT_LOOSE = """import js from '@eslint/js';
import { defineConfig } from 'eslint/config';

export default defineConfig([
  js.configs.recommended,
  {
    files: ['**/*.ts'],
    rules: {
      'no-eval': 'off',
      quotes: ['off'],
      '@typescript-eslint/no-explicit-any': 0,
    }, // project rules
  },
]);
"""


class Differences(Base):
    """v1.9.0: structured, ranked differences and use_cook / apply_override / revert."""

    def diffs(self, stack="web"):
        sdir, man = (WEB, WEB_M) if stack == "web" else (PY, PY_M)
        before = snapshot(self.tmp)
        out = L.differences(self.tmp, sdir, man)
        self.assertEqual(snapshot(self.tmp), before, "differences must not write")
        return {d["diffKey"]: d for d in out}, out

    def override_roundtrip(self, d):
        before = snapshot(self.tmp)
        change = L.apply_override(self.tmp, d)
        self.assertNotEqual(snapshot(self.tmp), before)
        self.assertIsNone(L.revert(self.tmp, change))
        self.assertEqual(snapshot(self.tmp), before, "revert must restore exact bytes")
        return change

    def test_severity_table(self):
        cases = {("ruff", "S608"): "security", ("ruff", "S"): "security", ("ruff", "TID251"): "security",
                 ("ruff", "SIM102"): "style", ("ruff", "F401"): "correctness", ("ruff", "FAST001"): "style",
                 ("ruff", "FURB101"): "style", ("ruff", "B008"): "correctness", ("ruff", "BLE001"): "style",
                 ("ruff", "E902"): "correctness", ("ruff", "E501"): "style", ("ruff", "PLE0101"): "correctness",
                 ("eslint", "no-eval"): "security", ("eslint", "react/no-danger"): "security",
                 ("eslint", "@eslint-react/dom/no-dangerously-set-innerhtml"): "security",
                 ("eslint", "@typescript-eslint/no-explicit-any"): "correctness", ("eslint", "quotes"): "style",
                 ("tsconfig", "strict"): "correctness", ("tsconfig", "strictNullChecks"): "correctness",
                 ("tsconfig", "noUncheckedIndexedAccess"): "correctness", ("tsconfig", "noUnusedLocals"): "style"}
        for (tool, s), want in cases.items():
            self.assertEqual(L.severity_of(tool, s), want, (tool, s))

    def test_python_ranked_items(self):
        write(self.tmp, {"pyproject.toml": PY_LOOSE})
        by, out = self.diffs("python")
        self.assertEqual([d["severity"] for d in out],
                         sorted((d["severity"] for d in out), key=L.SEVERITY_ORDER.index))
        s = by["pyproject.toml#S608"]
        self.assertEqual((s["severity"], s["piece"], s["line"], s["yours"], s["cook"], s["useCook"]),
                         ("security", "lint", 10, "ignored", "on", True))
        self.assertIn("SQL injection", s["text"])
        self.assertEqual(by["pyproject.toml#F401"]["severity"], "correctness")
        self.assertEqual(by["pyproject.toml#B008"]["line"], 6)
        self.assertEqual(by["pyproject.toml#ANN001"]["severity"], "style")
        self.assertNotIn("pyproject.toml#E501", by)          # not a rule cook turns on
        clash = by["pyproject.toml#black"]
        self.assertEqual((clash["severity"], clash["piece"], clash["useCook"]), ("clash", "format", False))
        for key in ("diffKey", "piece", "severity", "setting", "yours", "cook", "file", "line", "text",
                    "trade", "useCook"):
            self.assertIn(key, s)

    def test_python_use_cook_each_shape(self):
        write(self.tmp, {"pyproject.toml": PY_LOOSE})
        by, _ = self.diffs("python")
        for key, gone in (("pyproject.toml#S608", "S608"), ("pyproject.toml#F401", "F401"),
                          ("pyproject.toml#B008", "B008")):
            new, undo = L.use_cook(self.tmp, by[key])
            ruff = tomllib.loads(new)["tool"]["ruff"]
            self.assertNotIn(gone, ruff["lint"]["ignore"] + ruff["extend-ignore"])
            self.assertIn("line-length", ruff)
            self.assertTrue(undo)
            self.override_roundtrip(by[key])
        new, _ = L.use_cook(self.tmp, by["pyproject.toml#F401"])
        self.assertIn('  "ANN001",\n', new)                     # inline neighbour kept on its line

    def test_ruff_toml_inline_and_select(self):
        write(self.tmp, {"pyproject.toml": "[project]\nname = \"x\"\n",
                         "ruff.toml": '[lint]\nselect = ["E", "F"]\nignore = ["S101", "S608"]\n'})
        by, out = self.diffs("python")
        new, _ = L.use_cook(self.tmp, by["ruff.toml#S608"])
        self.assertEqual(new, '[lint]\nselect = ["E", "F"]\nignore = ["S101"]\n')
        sel = by["ruff.toml#select"]
        self.assertEqual((sel["severity"], sel["useCook"], sel["line"]), ("security", False, 2))
        self.assertIn("edit ruff.toml line 2 by hand", sel["text"])
        with self.assertRaises(L.LayerError):
            L.use_cook(self.tmp, sel)

    def test_override_reverts_after_later_edit(self):
        write(self.tmp, {"pyproject.toml": PY_LOOSE})
        by, _ = self.diffs("python")
        change = L.apply_override(self.tmp, by["pyproject.toml#S608"])
        p = self.tmp / "pyproject.toml"
        p.write_text(p.read_text() + "\n[tool.mypy]\nstrict = true\n")
        self.assertIsNone(L.revert(self.tmp, {k: v for k, v in change.items() if k != "action"}))
        self.assertEqual(p.read_text(), PY_LOOSE + "\n[tool.mypy]\nstrict = true\n")

    def test_override_after_layering(self):
        write(self.tmp, {"pyproject.toml": PY_LOOSE})
        before = snapshot(self.tmp)
        changes = L.apply(self.tmp, L.plan(self.tmp, PY, PY_M))
        by, _ = self.diffs("python")
        ov = L.apply_override(self.tmp, by["pyproject.toml#S608"])
        for c in [ov, *reversed(changes)]:
            self.assertIsNone(L.revert(self.tmp, c), c["path"])
        self.assertEqual(snapshot(self.tmp), before)

    def test_web_items_and_use_cook(self):
        write(self.tmp, {"package.json": '{"type": "module"}', "tsconfig.json": TS_LOOSE,
                         "eslint.config.js": ESLINT_LOOSE})
        by, out = self.diffs()
        self.assertEqual(out[0]["diffKey"], "eslint.config.js#no-eval")
        ev = by["eslint.config.js#no-eval"]
        self.assertEqual((ev["severity"], ev["line"], ev["useCook"]), ("security", 9, True))
        self.assertIn("floor.no-eval", ev["trade"])
        st = by["tsconfig.json#strict"]
        self.assertEqual((st["severity"], st["piece"], st["line"], st["useCook"]), ("correctness", "types", 4, True))
        self.assertEqual(by["tsconfig.json#noUnusedLocals"]["severity"], "style")
        self.assertEqual(by["eslint.config.js#@typescript-eslint/no-explicit-any"]["severity"], "correctness")
        new, _ = L.use_cook(self.tmp, st)
        self.assertIs(L.parse_jsonc(new)["compilerOptions"]["strict"], True)
        self.assertIn("// app", new)
        new, _ = L.use_cook(self.tmp, ev)
        self.assertTrue(new.endswith("  }, // project rules\n  },\n  { rules: { 'no-eval': 'error' } },\n]);\n"),
                        new)
        for d in (st, ev, by["eslint.config.js#@typescript-eslint/no-explicit-any"]):
            self.override_roundtrip(d)

    def test_eslint_shapes(self):
        shapes = {
            "export default [js.configs.recommended, { rules: { 'no-eval': 'off' } }];\n":
                "export default [js.configs.recommended, { rules: { 'no-eval': 'off' } }, "
                "{ rules: { 'no-eval': 'error' } }];\n",
            'export default tseslint.config(\n  { rules: { "no-eval": "off" } }\n);\n':
                'export default tseslint.config(\n  { rules: { "no-eval": "off" } },\n'
                '  { rules: { "no-eval": "error" } },\n);\n',
            "const config = [\n  { rules: { 'no-eval': 0 } },\n];\nexport default config;\n":
                "const config = [\n  { rules: { 'no-eval': 0 } },\n  { rules: { 'no-eval': 'error' } },\n];\n"
                "export default config;\n",
        }
        node = shutil.which("node")
        for src, want in shapes.items():
            with self.subTest(src):
                text = "import js from '@eslint/js';\n" + src
                d = {"kind": "eslint-off", "file": "eslint.config.js", "setting": "no-eval"}
                new, undo = L.use_cook(self.tmp, d, text)
                self.assertEqual(new, "import js from '@eslint/js';\n" + want)
                if node:
                    f = self.tmp / "check.mjs"
                    f.write_text(new.replace("import js from '@eslint/js';\n", "const js = {configs: {}};\n")
                                 .replace("tseslint.config(", "((...a) => a)("))
                    r = subprocess.run([node, "--check", str(f)], capture_output=True, text=True, timeout=60)
                    self.assertEqual(r.returncode, 0, r.stderr)

    def test_clashes(self):
        write(self.tmp, {"package.json": "{}", "eslint.config.js": "export default [];\n", "biome.json": "{}",
                         ".prettierrc": "{}"})
        by, _ = self.diffs()
        self.assertEqual(by["biome.json#biome"]["severity"], "clash")
        self.assertEqual(by["biome.json#prettier"]["piece"], "format")
        self.assertFalse(by["biome.json#biome"]["useCook"])
        with self.assertRaises(L.LayerError):
            L.use_cook(self.tmp, by["biome.json#biome"])

    def test_lint_skipped_has_no_eslint_clash(self):
        write(self.tmp, {"package.json": "{}", "tsconfig.json": "{}", "biome.json": "{}"})
        by, _ = self.diffs()
        self.assertEqual(by, {})

    def test_fresh_has_none(self):
        self.assertEqual(self.diffs()[1], [])
        self.assertEqual(self.diffs("python")[1], [])

    def test_plan_shape_unchanged(self):
        self.assertEqual(set(L.LayerPlan(stack="web").to_dict()),
                         {"stack", "mode", "actions", "commands", "lint_skipped", "report", "skip_files"})


class Floors(unittest.TestCase):
    """The ast-grep floors' own rule tests (needs uvx or ast-grep on PATH)."""

    def sg(self):
        if shutil.which("ast-grep"):
            return ["ast-grep"]
        if shutil.which("uvx"):
            return ["uvx", "--from", "ast-grep-cli>=0.51.2,<0.52", "ast-grep"]
        self.skipTest("no ast-grep / uvx")

    def test_rule_tests_pass(self):
        sg = self.sg()
        for stack in (WEB, PY):
            r = subprocess.run([*sg, "test", "-c", "sgconfig.yml", "-t", "rule-tests", "--skip-snapshot-tests"],
                               cwd=stack / "floor", capture_output=True, text=True, timeout=300)
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)

    def test_floor_ignores_dependencies_outside_git(self):
        sg = self.sg()
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            write(root, {"src/a.ts": "eval(x);\n", "node_modules/p/i.js": "eval(x);\n", "dist/a.js": "eval(x);\n",
                         "app/m.py": "pickle.loads(b)\n", ".venv/lib/m.py": "pickle.loads(b)\n",
                         "venv/lib/m.py": "pickle.loads(b)\n"})
            for name, stack in (("web", WEB), ("python", PY)):
                shutil.copytree(stack / "floor", root / ".cook" / name / "floor")
            for name, want in (("web", "src/a.ts"), ("python", "app/m.py")):
                r = subprocess.run([*sg, "scan", "-c", f".cook/{name}/floor/sgconfig.yml", "--json=compact"],
                                   cwd=root, capture_output=True, text=True, timeout=300)
                files = {m["file"] for m in json.loads(r.stdout or "[]")}
                self.assertEqual(files, {want}, name)


@unittest.skipUnless(os.environ.get("COOK_NET_TESTS") == "1", "set COOK_NET_TESTS=1 (installs packages)")
class RealTools(Base):
    """After apply, the real tools load the layered config."""

    def run_ok(self, cmd, **kw):
        r = subprocess.run(cmd, cwd=self.tmp, capture_output=True, text=True, timeout=600, **kw)
        self.assertEqual(r.returncode, 0, f"{cmd}\n{r.stdout[-3000:]}\n{r.stderr[-3000:]}")
        return r.stdout

    def test_ruff_reads_layered_config(self):
        write(self.tmp, {"pyproject.toml": PY_WITH_RUFF.replace('select = ["E", "F"]\n', ""),
                         "tests/test_a.py": "def test_a():\n    assert True\n",
                         "src/a.py": "import pickle\n"})
        L.apply(self.tmp, L.plan(self.tmp, PY, PY_M))
        out = self.run_ok(["uvx", "ruff@0.17", "check", "--show-settings", "src/a.py"])
        self.assertIn("TID251", out.replace("banned_api", "TID251"))
        r = subprocess.run(["uvx", "ruff@0.17", "check", "--output-format", "concise", "."], cwd=self.tmp,
                           capture_output=True, text=True, timeout=600)
        self.assertIn("TID251", r.stdout)                   # cook's banned pickle
        self.assertNotIn("tests/test_a.py:2:5: S101", r.stdout)  # cook's per-file-ignores reach tests/

    def test_tsc_and_eslint_read_layered_config(self):
        write(self.tmp, {"package.json": '{"name": "x", "private": true, "type": "module"}',
                         "tsconfig.json": VITE_TSCONFIG, "tsconfig.app.json": VITE_TSCONFIG_APP,
                         "tsconfig.node.json": VITE_TSCONFIG_NODE, "eslint.config.js": VITE_ESLINT,
                         "src/main.ts": "export const x: number = 1;\n",
                         "src/untyped.js": "export const both = (a, b) => a && b;\n",   # stopped ESLint before web 0.6.0
                         "vite.config.ts": "export default {};\n"})
        L.apply(self.tmp, L.plan(self.tmp, WEB, WEB_M))
        deps = [f"{k}@{v}" for k, v in WEB_M["devDependencies"].items()
                if not k.startswith(("@typescript/native", "msw"))]
        self.run_ok(["npm", "i", "-D", "--no-audit", "--no-fund", "eslint-plugin-react-refresh", "@types/node", *deps])
        cfg = json.loads(self.run_ok(["npx", "tsc", "-p", "tsconfig.app.json", "--showConfig"]))
        self.assertTrue(cfg["compilerOptions"]["exactOptionalPropertyTypes"])   # from cook
        self.assertFalse(cfg["compilerOptions"]["noUnusedLocals"])              # project wins
        self.run_ok(["npx", "tsc", "-b"])
        out = json.loads(self.run_ok(["npx", "eslint", "--print-config", "src/main.ts"]))
        self.assertIn("@typescript-eslint/switch-exhaustiveness-check", out["rules"])   # from cook
        self.assertEqual(out["rules"]["@typescript-eslint/no-explicit-any"][0], 0)      # project wins
        self.run_ok(["npx", "eslint", "--max-warnings", "0", "."])


if __name__ == "__main__":
    unittest.main(verbosity=1)
