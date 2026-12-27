#!/usr/bin/env python3
"""Tests for scripts/check_stacks.py (v1.7.0 Phase 0, v1.8.0 custom stacks, v1.9.0 pieces). Dev tool, stdlib only.

    python3 tests/test_check_stacks.py

Writes only to a temp folder.
"""
from __future__ import annotations

import copy
import json
import sys
import tempfile
import unittest
from pathlib import Path

COOK_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(COOK_ROOT / "scripts"))
import check_stacks as cs  # noqa: E402

SCHEMA = json.loads(cs.SCHEMA.read_text(encoding="utf-8"))
WEB = COOK_ROOT / "stacks" / "web" / "stack.json"
PY = COOK_ROOT / "stacks" / "python" / "stack.json"
GO = COOK_ROOT / "stacks" / "go" / "stack.json"
RUST = COOK_ROOT / "stacks" / "rust" / "stack.json"
KOTLIN = COOK_ROOT / "stacks" / "kotlin" / "stack.json"

MINIMAL = {
    "name": "demo",
    "version": "1.0.0",
    "language": "python",
    "files": [{"from": "pyproject.toml", "to": "pyproject.toml"}],
    "layer": [{"file": "pyproject.toml", "kind": "ruff-extend", "base": "ruff.toml"}],
    "floor": {"config": "floor/sgconfig.yml", "rules": "floor/rules/"},
    "commands": {
        "typecheck": "ty check", "lint": "ruff check .", "lintFile": "ruff check {file}",
        "floor": "ast-grep scan -c .cook/demo/floor/sgconfig.yml",
        "floorFile": "ast-grep scan -c .cook/demo/floor/sgconfig.yml {file}",
        "test": "pytest",
    },
}


CUSTOM = {
    "name": "custom-backend",
    "version": "1",
    "source": "custom",
    "repoId": "git:0123456789abcdef",
    "partRoot": "backend",
    "language": "go",
    "detectedFrom": ["go.mod", "Makefile:lint"],
    "commands": {"typecheck": "go build ./...", "lint": "make lint",
                 "lintFile": "gofmt -l {file}", "test": "go test ./..."},
    "fileGlobs": ["**/*.go"],
    "protectedFiles": [".golangci.yml"],
    "proof": {"typecheck": "passed", "lint": "findings", "lintFile": "passed", "test": "not-run"},
    "dropped": [{"slot": "typecheck", "command": "npm run typecheck", "reason": "exit 127: command not found"}],
}


def schema_errors(doc) -> list[str]:
    return cs.validate(doc, SCHEMA, SCHEMA)


class ShippedStacks(unittest.TestCase):
    def test_schema_valid(self):
        for p in (WEB, PY):
            with self.subTest(stack=p.parent.name):
                self.assertEqual(schema_errors(json.loads(p.read_text())), [])

    def test_full_check_valid(self):
        # Includes the on-disk checks: needs Phase 3's layer/ and floor/ files.
        for p in (WEB, PY):
            with self.subTest(stack=p.parent.name):
                self.assertEqual(cs.check(p, SCHEMA), [])

    def test_cli_default_runs_all(self):
        self.assertEqual(cs.main([]), 0)


class Pieces(unittest.TestCase):
    """v1.9.0: every file, layer entry, package, install tool and command belongs to one piece."""

    def shipped(self, path: Path) -> dict:
        return json.loads(path.read_text(encoding="utf-8"))

    def errs(self, doc: dict, path: Path) -> list[str]:
        return schema_errors(doc) + cs.pieces_checks(doc, path.parent, True)

    def test_shipped_pieces(self):
        for p in (WEB, PY, GO, RUST, KOTLIN):
            doc = self.shipped(p)
            with self.subTest(stack=p.parent.name):
                self.assertEqual(self.errs(doc, p), [])
                self.assertEqual(set(doc["pieces"]) >= {"types", "lint", "tests", "floor", "skill"}, True)
                if doc["name"] != "kotlin":   # formatting there is ktlint, in the lint piece
                    self.assertIn("format", doc["pieces"])
                self.assertEqual(doc["pieces"]["floor"]["rules"], doc["floor"]["rules"])
                self.assertEqual(doc["pieces"]["floor"]["needs"], [])   # D1: no dependency can drop the floor
        self.assertEqual(self.shipped(WEB)["version"], "0.6.0")
        self.assertEqual(self.shipped(PY)["version"], "0.4.0")
        self.assertEqual(self.shipped(PY)["pieces"]["packages"]["files"], ["pyproject.toml"])
        go = self.shipped(GO)
        self.assertEqual((go["version"], go["language"]), ("0.3.0", "go"))
        self.assertNotIn("devDependencies", go)   # Go stacks install nothing (v1.11.0)
        rust = self.shipped(RUST)
        self.assertEqual((rust["version"], rust["language"]), ("0.1.0", "rust"))
        self.assertNotIn("devDependencies", rust)
        kotlin = self.shipped(KOTLIN)
        self.assertEqual((kotlin["version"], kotlin["language"]), ("0.1.0", "kotlin"))
        self.assertNotIn("devDependencies", kotlin)

    def test_rejected(self):
        cases = {
            "file in no piece": (WEB, lambda d: d["pieces"]["skill"].update(files=[]), "belongs to no piece"),
            "file in two pieces": (WEB, lambda d: d["pieces"]["tests"]["files"].append("tsconfig.json"),
                                   "belongs to 2 pieces"),
            "unknown file": (WEB, lambda d: d["pieces"]["skill"]["files"].append("nope.md"), "is not a files[].to"),
            "package in no piece": (WEB, lambda d: d["pieces"]["tests"]["packages"].remove("msw"),
                                    "dev dependency 'msw' belongs to no piece"),
            "python package in no piece": (PY, lambda d: d["pieces"]["types"].update(packages=[]),
                                           "dev dependency 'ty' belongs to no piece"),
            "python unknown package": (PY, lambda d: d["pieces"]["types"]["packages"].append("mypy"),
                                       "is not a dev dependency"),
            "command in no piece": (PY, lambda d: d["pieces"]["packages"]["commands"].remove("audit"),
                                    "command 'audit' belongs to no piece"),
            "layer in no piece": (WEB, lambda d: d["pieces"]["lint"].pop("layer"), "layer[].file"),
            "tool in no piece": (WEB, lambda d: d["pieces"]["floor"].pop("installTools"), "installTools entry"),
            "unknown need": (WEB, lambda d: d["pieces"].pop("packages"), "'packages' is not a piece"),
            "needs itself": (WEB, lambda d: d["pieces"]["skill"].update(needs=["skill"]), "cannot need itself"),
            "cycle": (WEB, lambda d: d["pieces"]["packages"].update(needs=["types"]), "round in a circle"),
            "floor rules wrong": (WEB, lambda d: d["pieces"]["floor"].update(rules="floor/x/"), "pieces.floor.rules"),
            "rules outside floor": (WEB, lambda d: d["pieces"]["lint"].update(rules="floor/rules/"),
                                    "only the floor piece"),
            "no floor piece": (WEB, lambda d: (d["pieces"].pop("floor"),
                                               d["pieces"]["packages"].update(installTools=["@ast-grep/cli@~0.51.4"],
                                                                              commands=["floor", "floorFile"])),
                               "pieces.floor: required"),
            "unknown piece id": (WEB, lambda d: d["pieces"].update(hooks={}), "unknown field 'hooks'"),
            "unknown piece field": (WEB, lambda d: d["pieces"]["lint"].update(tool="x"), "unknown field 'tool'"),
        }
        for label, (path, fn, needle) in cases.items():
            with self.subTest(label):
                doc = self.shipped(path)
                fn(doc)
                errs = self.errs(doc, path)
                self.assertTrue(any(needle in e for e in errs), (needle, errs))

    def test_javascript_block(self):
        """Web 0.6.0: what a project with only JavaScript gets instead."""
        js = self.shipped(WEB)["javascript"]
        self.assertFalse([f["to"] for f in js["files"] if f["to"].endswith((".ts", ".json"))])
        self.assertFalse([g for g in js["testFiles"] + js["e2eFiles"] if g.endswith((".ts", ".tsx"))])
        self.assertNotIn("typescript", js["without"])   # typescript-eslint needs it
        cases = {
            "missing file": (lambda j: j["files"][0].update({"from": "javascript/nope.js"}), "javascript.files[0].from"),
            "same destination twice": (lambda j: j["files"].append(dict(j["files"][0])), "used more than once"),
            "unknown package": (lambda j: j["without"].append("nope"), "'nope' is not a dev dependency"),
            "unknown field": (lambda j: j.update(commands={}), "unknown field 'commands'"),
            "no testFiles": (lambda j: j.pop("testFiles"), "missing required field 'testFiles'"),
        }
        for label, (fn, needle) in cases.items():
            with self.subTest(label):
                doc = self.shipped(WEB)
                fn(doc["javascript"])
                errs = schema_errors(doc) + cs.disk_checks(doc, WEB)
                self.assertTrue(any(needle in e for e in errs), (needle, errs))

    def test_required_only_when_shipped(self):
        doc = self.shipped(WEB)
        doc.pop("pieces")
        self.assertIn("pieces: required", cs.pieces_checks(doc, WEB.parent, True)[0])
        self.assertEqual(cs.pieces_checks(doc, WEB.parent, False), [])
        self.assertEqual(schema_errors(MINIMAL), [])                      # optional in the schema


class ProjectManifest(unittest.TestCase):
    def test_parts_manifest_valid(self):
        doc = {"name": "shop", "parts": [
            {"root": "frontend", "stack": "web", "source": "cook"},
            {"root": "backend", "stack": "go-api", "source": "custom"},
            {"root": ".", "stack": "python"},
        ]}
        self.assertEqual(schema_errors(doc), [])
        self.assertEqual(cs.disk_checks(doc, Path("x.json")), [])

    def test_parts_rejected(self):
        bad = {
            "empty parts": {"parts": []},
            "escaping root": {"parts": [{"root": "../other", "stack": "web"}]},
            "absolute root": {"parts": [{"root": "/srv/app", "stack": "web"}]},
            "bad source": {"parts": [{"root": "a", "stack": "web", "source": "heph"}]},
            "missing stack": {"parts": [{"root": "a"}]},
            "unknown field": {"parts": [{"root": "a", "stack": "web", "path": "x"}]},
        }
        for label, doc in bad.items():
            with self.subTest(label):
                self.assertNotEqual(schema_errors(doc), [])

    def test_parts_disk_rejected(self):
        dup = {"parts": [{"root": "a", "stack": "web"}, {"root": "a/", "stack": "python"}]}
        self.assertTrue(any("more than once" in e for e in cs.disk_checks(dup, Path("x"))))
        nostack = {"parts": [{"root": "a", "stack": "cobol"}]}
        self.assertTrue(any("no cook stack" in e for e in cs.disk_checks(nostack, Path("x"))))


class CustomStacks(unittest.TestCase):
    def errs(self, doc, where: Path = Path("x") / "stack.json") -> list[str]:
        return schema_errors(doc) + cs.disk_checks(doc, where)

    def mutate(self, fn) -> list[str]:
        doc = copy.deepcopy(CUSTOM)
        fn(doc)
        return self.errs(doc)

    def test_valid(self):
        self.assertEqual(self.errs(CUSTOM), [])
        minimal = {k: CUSTOM[k] for k in ("name", "version", "source", "repoId", "partRoot", "language", "fileGlobs")}
        minimal.update(commands={"lint": "x"}, proof={"lint": "passed"})
        self.assertEqual(self.errs(minimal), [])
        root = copy.deepcopy(CUSTOM)
        root.update(partRoot=".", name="custom-root", repoId="path:fedcba9876543210")
        self.assertEqual(self.errs(root), [])
        v19 = copy.deepcopy(CUSTOM)                         # v1.9.0 fields
        v19["commands"].update(format="dart format --output=none --set-exit-if-changed .", lint="biome check .")
        v19["proof"].update(format="findings")
        v19.update(kind="dart", other={"lint": {"command": "biome check .", "file": "biome check {file}"}},
                   issues={"lint": {"total": 214, "byRule": {"S608": 3}, "source": "proof"},
                           "format": {"total": 0, "source": "none"}})
        v19["dropped"].append({"slot": "format", "command": "x", "reason": "exit 127: command not found"})
        self.assertEqual(self.errs(v19), [])

    def test_rejected(self):
        cases = {
            "only a test": lambda d: d.update(commands={"test": "go test ./..."}, proof={"test": "not-run"}),
            "lintFile without {file}": lambda d: d["commands"].update(lintFile="gofmt -l ."),
            "floor command": lambda d: (d["commands"].update(floor="x"), d["proof"].update(floor="passed")),
            "stack field files": lambda d: d.update(files=[{"from": "a", "to": "a"}]),
            "no repoId": lambda d: d.pop("repoId"),
            "bad repoId": lambda d: d.update(repoId="git:xyz"),
            "no proof": lambda d: d.pop("proof"),
            "proof missing for a command": lambda d: d["proof"].pop("lint"),
            "proof for no command": lambda d: d["commands"].pop("lint"),
            "test was run": lambda d: d["proof"].update(test="passed"),
            "check not run": lambda d: d["proof"].update(lint="not-run"),
            "bad name": lambda d: d.update(name="backend"),
            "escaping partRoot": lambda d: d.update(partRoot="../x"),
            "dropped without reason": lambda d: d["dropped"][0].pop("reason"),
            "dropped bad slot": lambda d: d["dropped"][0].update(slot="floor"),
            "no fileGlobs": lambda d: d.pop("fileGlobs"),
            "bad kind": lambda d: d.update(kind="cobol"),
            "other without command": lambda d: d.update(other={"lint": {"file": "x {file}"}}),
            "other file without {file}": lambda d: d.update(other={"lint": {"command": "x", "file": "x ."}}),
            "other for no command": lambda d: (d["commands"].pop("typecheck"), d["proof"].pop("typecheck"),
                                               d.update(other={"typecheck": {"command": "x"}})),
            "other bad slot": lambda d: d.update(other={"floor": {"command": "x"}}),
            "issues negative": lambda d: d.update(issues={"lint": {"total": -1}}),
            "issues bad source": lambda d: d.update(issues={"lint": {"total": 1, "source": "guess"}}),
            "format proof not-run": lambda d: (d["commands"].update(format="x"), d["proof"].update(format="not-run")),
        }
        for label, fn in cases.items():
            with self.subTest(label):
                self.assertNotEqual(self.mutate(fn), [], label)

    def test_folder_must_match_part(self):
        good = Path("repo/.cook/stacks/backend/stack.json")
        self.assertEqual(cs.custom_checks(CUSTOM, good), [])
        wrong = Path("repo/.cook/stacks/frontend/stack.json")
        self.assertTrue(any("belongs in .cook/stacks/backend/" in e for e in cs.custom_checks(CUSTOM, wrong)))
        nested = dict(CUSTOM, partRoot="services/api", name="custom-services-api")
        self.assertEqual(cs.custom_checks(nested, Path("r/.cook/stacks/services-api/stack.json")), [])

    def test_never_in_shipped_stacks(self):
        errs = cs.custom_checks(CUSTOM, cs.STACKS / "backend" / "stack.json")
        self.assertTrue(any("never ship" in e for e in errs))

    def test_cli_custom(self):
        with tempfile.TemporaryDirectory() as tmp:
            man = Path(tmp) / ".cook" / "stacks" / "backend" / "stack.json"
            man.parent.mkdir(parents=True)
            man.write_text(json.dumps(CUSTOM))
            self.assertEqual(cs.main(["--custom", str(man)]), 0)
            self.assertEqual(cs.main([str(man)]), 0)  # routed by source: custom
            self.assertEqual(cs.main(["--custom", str(WEB)]), 1)  # a shipped stack is not custom
            bad = dict(CUSTOM, commands={"test": "go test ./..."}, proof={"test": "not-run"})
            man.write_text(json.dumps(bad))
            self.assertEqual(cs.main(["--custom", str(man)]), 1)


class BrokenStacks(unittest.TestCase):
    def test_minimal_valid(self):
        self.assertEqual(schema_errors(MINIMAL), [])

    def mutate(self, fn) -> list[str]:
        doc = copy.deepcopy(MINIMAL)
        fn(doc)
        return schema_errors(doc)

    def test_rejected(self):
        cases = {
            "no commands": lambda d: d.pop("commands"),
            "lintFile without {file}": lambda d: d["commands"].update(lintFile="ruff check ."),
            "testByTag without {tag}": lambda d: d["commands"].update(testByTag="pytest {file}"),
            "floor without floor commands": lambda d: d["commands"].pop("floorFile"),
            "typescript without devDependencies": lambda d: d.update(language="typescript"),
            "unknown top-level field": lambda d: d.update(protectedfile=["x"]),
            "bad version": lambda d: d.update(version="1.0"),
            "files escape": lambda d: d["files"].append({"from": "../x", "to": "x"}),
            "layer missing kind": lambda d: d["layer"][0].pop("kind"),
            "detect without files": lambda d: d.update(detect={"weight": 1}),
            "weight negative": lambda d: d.update(detect={"files": ["a"], "weight": -1}),
            "duplicate protectedFiles": lambda d: d.update(protectedFiles=["a", "a"]),
            "language unknown": lambda d: d.update(language="cobol"),
        }
        for label, fn in cases.items():
            with self.subTest(label):
                self.assertNotEqual(self.mutate(fn), [], label)

    def test_disk_checks(self):
        with tempfile.TemporaryDirectory() as tmp:
            d = Path(tmp) / "demo"
            d.mkdir()
            man = d / "stack.json"
            man.write_text(json.dumps(MINIMAL))
            errs = cs.check(man, SCHEMA)
            for needle in ("files[0].from", "layer[0].base", "floor.config", "floor.rules"):
                self.assertTrue(any(e.startswith(needle) for e in errs), (needle, errs))
            (d / "pyproject.toml").write_text("")
            (d / "layer").mkdir()
            (d / "layer" / "ruff.toml").write_text("")
            (d / "floor" / "rules").mkdir(parents=True)
            (d / "floor" / "sgconfig.yml").write_text("")
            self.assertEqual(cs.check(man, SCHEMA), [])
            doc = copy.deepcopy(MINIMAL)
            doc["commands"]["floor"] = "ast-grep scan"
            man.write_text(json.dumps(doc))
            self.assertTrue(any(e.startswith("commands.floor:") for e in cs.check(man, SCHEMA)))
            man.write_text("{not json")
            self.assertTrue(cs.check(man, SCHEMA)[0].startswith("not valid JSON"))


if __name__ == "__main__":
    unittest.main(verbosity=1)
