#!/usr/bin/env python3
"""Tests for scripts/cook_pieces.py (v1.9.0). Dev tool, stdlib only.

    python3 tests/test_cook_pieces.py

Pure-module tests: every input is a fixture facts dict (the contract's
"Facts" shape), so no repo, tool or network is needed. Shipped stack.json
files are read only through the module (floor rule names, pieces map).
"""
from __future__ import annotations

import copy
import json
import sys
import unittest
from pathlib import Path

COOK_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(COOK_ROOT / "scripts"))
import cook_pieces as cp  # noqa: E402

PY_FLOOR = ["cors-wildcard-credentials", "fastapi-debug-true", "fastapi-max-body-size", "jwt-decode-unverified",
            "subprocess-needs-timeout", "subprocess-shell-true", "unsafe-deserialisation"]
WEB_FLOOR = ["dangerous-html-unsanitised", "javascript-url", "no-eval", "no-new-function",
             "postmessage-wildcard", "secret-in-vite-env", "token-in-web-storage"]


def floor_ops(stack: str, stems: list[str]) -> list[dict]:
    ops = [{"kind": "floor", "path": f".cook/{stack}/floor/sgconfig.yml", "piece": "floor"}]
    return ops + [{"kind": "floor", "path": f".cook/{stack}/floor/rules/{s}.yml", "piece": "floor"} for s in stems]


def python_hybrid() -> dict:
    """api/: Ruff + pytest already, a PostToolUse ruff hook, S608 ignored."""
    return {
        "root": "api", "kind": "python", "cookStack": "python",
        "cookPlan": {"stack": "python", "mode": "layered", "lintSkipped": False, "swaps": [],
                     "ops": [{"kind": "layer", "path": "pyproject.toml", "action": "layered", "piece": "lint"},
                             {"kind": "create", "path": "tests/conftest.py", "piece": "tests"},
                             *floor_ops("python", PY_FLOOR),
                             {"kind": "append", "path": ".gitignore", "lines": [".venv/", ".ruff_cache/"],
                              "piece": "gitignore"},
                             {"kind": "create", "path": ".claude/skills/cook-python/SKILL.md", "piece": "skill"}],
                     "packages": ["ty>=0.1", "pytest-socket>=0.7", "ast-grep-cli>=0.51.2,<0.52"],
                     "protectProjectLintConfig": ["pyproject.toml"]},
        "custom": {"commands": {"lint": "ruff check .", "lintFile": "ruff check {file}", "test": "pytest"},
                   "proof": {"lint": "findings", "lintFile": "passed", "test": "not-run"},
                   "sources": {"lint": "pyproject.toml"}},
        "harness": {"claudeHooks": [{"event": "PostToolUse", "command": "ruff check $FILE", "job": "lint",
                                     "source": ".claude/settings.json"}],
                    "formatter": {"tool": "ruff format", "source": "pyproject.toml"}},
        "differences": [
            {"diffKey": "pyproject.toml#S608", "piece": "lint", "severity": "security", "setting": "S608",
             "text": "your config turns off S608 (SQL injection). cook recommends on.", "trade": "x",
             "file": "pyproject.toml", "line": 41, "useCook": True},
            {"diffKey": "pyproject.toml#E501", "piece": "lint", "severity": "style", "setting": "E501",
             "text": "line length 120 (cook: 100)", "file": "pyproject.toml", "line": 12, "useCook": True},
        ],
        "issues": {"lint": {"total": 214, "byRule": {"S608": 120, "E501": 60, "F401": 30, "B008": 4},
                            "source": "proof"}},
        "floorEvidence": {"floor.subprocess-needs-timeout": ["jobs.py:12"]},
        "kits": [], "prefs": [], "lockPart": None,
    }


def web_fresh() -> dict:
    """Repo root: React + Vite, no linter, no type config yet."""
    return {
        "root": ".", "kind": "web", "cookStack": "web",
        "cookPlan": {"stack": "web", "mode": "fresh", "lintSkipped": False,
                     "swaps": ["typescript: not installed -> TS 6 compatibility alias for ESLint "
                               "(npm:@typescript/typescript6@^6.0.2); tsc still runs TS 7 via @typescript/native"],
                     "ops": [{"kind": "create", "path": "tsconfig.json", "piece": "types"},
                             {"kind": "create", "path": "eslint.config.js", "piece": "lint"},
                             {"kind": "create", "path": "vitest.config.ts", "piece": "tests"},
                             {"kind": "create", "path": ".claude/skills/cook-web/SKILL.md", "piece": "skill"},
                             *floor_ops("web", WEB_FLOOR),
                             {"kind": "append", "path": ".gitignore", "lines": ["node_modules/"], "piece": "gitignore"}],
                     "packages": ["@typescript/native@npm:typescript@~7.0.2", "typescript@npm:x", "eslint@^10",
                                  "vitest@^5.1.2", "@ast-grep/cli@~0.51.4"],
                     "protectProjectLintConfig": []},
        "custom": None, "harness": {}, "differences": [], "issues": {}, "floorEvidence": {},
        "kits": [], "prefs": [], "lockPart": None,
    }


def go_custom() -> dict:
    return {
        "root": "svc", "kind": "go", "cookStack": None, "cookPlan": None,
        "custom": {"commands": {"typecheck": "go build -o /dev/null ./...", "lint": "go vet ./...",
                                "lintFile": "gofmt -l {file}", "test": "go test ./..."},
                   "proof": {"typecheck": "passed", "lint": "passed", "test": "not-run"},
                   "protectedFiles": [".golangci.yml"]},
        "harness": {"claudeHooks": []}, "differences": [], "issues": {}, "floorEvidence": {},
        "kits": [], "prefs": [], "lockPart": None,
    }


def react_native() -> dict:
    return {
        "root": "mobile", "kind": "react-native", "cookStack": "web", "cookPlan": None,
        "custom": {"commands": {"typecheck": "pnpm run typecheck", "lint": "pnpm run lint",
                                "test": "pnpm run test"}, "proof": {}},
        "harness": {}, "differences": [], "issues": {}, "floorEvidence": {}, "kits": [], "prefs": [],
        "lockPart": None,
    }


def swift_xcode() -> dict:
    return {
        "root": "ios", "kind": "swift", "cookStack": None, "cookPlan": None,
        "custom": {"commands": {"lint": "swiftlint lint", "lintFile": "swiftlint lint {file}"},
                   "proof": {"lint": "passed"}, "protectedFiles": [".swiftlint.yml"],
                   "optional": [{"slot": "typecheck", "command": "xcodebuild build",
                                 "reason": "xcodebuild takes minutes; offered off (M1)"}]},
        "harness": {}, "differences": [], "issues": {}, "floorEvidence": {}, "prefs": [], "lockPart": None,
        "kits": [
            {"kit": "swiftlint", "piece": "lint", "default": "KEEP", "files": [{"to": ".swiftlint.yml"}],
             "layer": "parent_config", "why": "your .swiftlint.yml stays"},
            {"kit": "swift-format", "piece": "format", "default": "ADD", "files": [{"to": ".swift-format"}],
             "why": "no formatter set up yet"},
            {"kit": "xcode-warnings", "piece": "types", "default": "REPORT", "files": [],
             "reportLine": "Set SWIFT_TREAT_WARNINGS_AS_ERRORS = YES in Xcode build settings"},
            {"kit": "apple-release-check", "piece": "release", "default": "OFF",
             "files": [{"to": "scripts/verify-release.sh"}], "why": "a release step, not an edit check"},
        ],
    }


def rows_by(rows):
    return {r["piece"]: r for r in rows}


class Recommend(unittest.TestCase):
    def test_starts(self):
        self.assertEqual(cp.recommend(python_hybrid())["start"], "hybrid")
        self.assertEqual(cp.recommend(web_fresh())["start"], "web")
        self.assertEqual(cp.recommend(go_custom())["start"], "custom")
        rn = cp.recommend(react_native())
        self.assertEqual(rn["start"], "custom")          # M3: never web
        self.assertIn("React Native", rn["reason"])

    def test_reason_is_one_short_sentence(self):
        r = cp.recommend(python_hybrid())
        self.assertIn("You already run Ruff", r["reason"])
        self.assertIn("security floor", r["reason"])
        self.assertLess(len(r["short"]), 90)

    def test_prefs_move_the_start(self):
        f = web_fresh()
        f["custom"] = {"commands": {"lint": "biome check ."}}
        self.assertEqual(cp.recommend(f)["start"], "hybrid")
        f["prefs"] = [{"part": "*", "piece": "lint", "want": "cook", "source": "CLAUDE.md:3", "text": "cook lint"}]
        self.assertEqual(cp.recommend(f)["start"], "web")
        g = web_fresh()
        g["prefs"] = [{"part": ".", "piece": "lint", "want": "keep", "source": "AGENTS.md:9", "text": "keep mine"}]
        self.assertEqual(cp.recommend(g)["start"], "hybrid")

    def test_starts_offered(self):
        self.assertEqual(cp._Ctx(python_hybrid()).starts(), ["python", "custom", "hybrid", "blank"])
        self.assertEqual(cp._Ctx(go_custom()).starts(), ["custom", "blank"])
        self.assertNotIn("web", cp._Ctx(react_native()).starts())


class Rows(unittest.TestCase):
    def test_order(self):
        order = [r["piece"] for r in cp.build_rows(python_hybrid())]
        floor = [f"floor.{s}" for s in PY_FLOOR]
        self.assertEqual(order, ["types", "lint", "format", "tests", *floor, "packages", "gitignore", "hook.pre",
                                 "guard.configs", "hook.post", "hook.stop", "skill"])
        w = [r["piece"] for r in cp.build_rows(web_fresh())]
        self.assertEqual(w.index("packages.swap"), w.index("packages") + 1)

    def test_row_shape(self):
        keys = {"part", "piece", "recommend", "recommendLabel", "yours", "choice", "option", "why", "issues",
                "needs", "droppedBy", "note", "skipReason"}
        for f in (python_hybrid(), web_fresh(), go_custom(), react_native(), swift_xcode()):
            for r in cp.build_rows(f):
                self.assertTrue(keys <= set(r), r)
                self.assertIn(r["choice"], cp.CHOICES)

    def test_hybrid_python(self):
        rows = rows_by(cp.build_rows(python_hybrid()))
        self.assertEqual((rows["types"]["choice"], rows["types"]["option"]), ("ADD", "cook:ty"))
        self.assertEqual(rows["lint"]["choice"], "ADD")       # layered: cook's settings under yours
        self.assertIn("1 difference ↓", rows["lint"]["why"])
        self.assertEqual(rows["lint"]["issues"], 214)
        self.assertEqual(rows["format"]["choice"], "KEEP")
        self.assertEqual(rows["hook.post"]["choice"], "ASK")  # user already lints on edit
        self.assertIn("jobs.py:12", rows["floor.subprocess-needs-timeout"]["why"])
        self.assertEqual(rows["gitignore"]["recommendLabel"], "2 lines")

    def test_different_tool_is_kept_in_hybrid(self):
        f = python_hybrid()
        f["custom"]["commands"]["typecheck"] = "mypy ."
        r = rows_by(cp.build_rows(f))["types"]
        self.assertEqual((r["choice"], r["option"]), ("KEEP", "yours:mypy"))
        self.assertEqual(cp.selected(cp.build_rows(f))["yours"]["types"], {"command": "mypy ."})

    def test_lint_skipped_keeps_their_linter(self):
        f = web_fresh()
        f["cookPlan"]["lintSkipped"] = True
        f["cookPlan"]["protectProjectLintConfig"] = ["biome.json"]
        r = rows_by(cp.build_rows(f))["lint"]
        self.assertEqual((r["choice"], r["option"]), ("KEEP", "yours:own"))
        self.assertIn("biome.json", r["yours"])

    def test_every_choice_value_appears(self):
        seen = set()
        for f in (python_hybrid(), web_fresh(), go_custom(), react_native(), swift_xcode()):
            seen |= {r["choice"] for r in cp.build_rows(f)}
        seen |= {r["choice"] for r in cp.build_rows(go_custom(), cp.flags_to_choices(["lint"], [], {"svc": None}))}
        self.assertEqual(seen, set(cp.CHOICES))

    def test_custom_go(self):
        rows = rows_by(cp.build_rows(go_custom()))
        self.assertEqual(rows["types"]["option"], "yours:go-build")
        self.assertEqual(rows["lint"]["choice"], "KEEP")
        self.assertNotIn("skill", rows)
        self.assertFalse([p for p in rows if p.startswith("floor.")])
        self.assertEqual(rows["guard.configs"]["choice"], "ADD")

    def test_shortcut_rows_get_d7_note(self):
        rows = rows_by(cp.build_rows(react_native()))
        self.assertEqual(rows["lint"]["note"], cp.D7_NOTE)
        self.assertEqual(rows["lint"]["option"], "yours:script-lint")
        self.assertEqual(rows["format"]["choice"] if "format" in rows else None, None)

    def test_swift_kits_and_m1(self):
        rows = rows_by(cp.build_rows(swift_xcode()))
        self.assertEqual((rows["types"]["choice"], rows["types"]["yours"]), ("OFF", "xcodebuild build"))
        self.assertEqual(rows["kit.swiftlint"]["choice"], "KEEP")
        self.assertEqual(rows["kit.swift-format"]["choice"], "ADD")
        self.assertEqual(rows["release"]["choice"], "OFF")
        self.assertEqual(rows["tests"]["choice"], "SKIP")
        self.assertNotIn("kit.xcode-warnings", rows)
        built = cp.build_all([swift_xcode()])[0]
        self.assertIn("SWIFT_TREAT_WARNINGS_AS_ERRORS", built["report"][0])
        on = cp.build_rows(swift_xcode(), {"choicesVersion": 1, "parts": {"ios": {"pieces": {"types": "yours:xcodebuild"}}}})
        self.assertEqual(rows_by(on)["types"]["choice"], "KEEP")

    def test_v180_equivalent_default(self):
        """No flags: nothing that is on today turns OFF; ASK only on the
        documented ask-first items."""
        for f in (python_hybrid(), web_fresh(), go_custom()):
            rows = cp.build_rows(f)
            self.assertFalse([r["piece"] for r in rows if r["choice"] == "OFF"], f["root"])
            asks = {r["piece"] for r in rows if r["choice"] == "ASK"}
            self.assertLessEqual(asks, set(cp.ASK_FIRST))
        self.assertEqual({r["piece"] for r in cp.build_rows(web_fresh()) if r["choice"] == "ASK"}, {"packages.swap"})


class Dependencies(unittest.TestCase):
    def test_piece_deps(self):
        deps = cp.piece_deps(cp.load_manifest("web"), ["floor.a", "floor.b"])
        self.assertEqual(deps["types"], ["packages"])
        self.assertEqual(deps["hook.post"], ["lint", "floor.a", "floor.b"])
        self.assertEqual(deps["packages.swap"], ["lint"])
        self.assertEqual(deps["guard.configs"], ["hook.pre"])
        self.assertIn("types", cp.piece_deps(None)["hook.stop"])

    def test_off_lint_drops_post_hook_in_custom(self):
        rows = rows_by(cp.build_rows(go_custom(), cp.flags_to_choices(["lint"], [], {"svc": None})))
        self.assertEqual(rows["lint"]["by"], "user")
        self.assertEqual((rows["hook.post"]["choice"], rows["hook.post"]["droppedBy"]), ("OFF", "lint"))
        self.assertEqual(rows["hook.post"]["why"], "needs lint, which is off")
        self.assertEqual(rows["hook.stop"]["choice"], "ADD")   # types still on

    def test_post_hook_survives_while_floor_on(self):
        rows = rows_by(cp.build_rows(web_fresh(), cp.flags_to_choices(["lint"], [], {".": None})))
        self.assertEqual(rows["hook.post"]["choice"], "ADD")
        self.assertEqual(rows["packages.swap"]["choice"], "OFF")
        floor_off = ["lint"] + [f"floor.{s}" for s in WEB_FLOOR]
        rows = rows_by(cp.build_rows(web_fresh(), cp.flags_to_choices(floor_off, [], {".": None})))
        self.assertEqual(rows["hook.post"]["choice"], "OFF")
        self.assertIn("lint or floor rules", rows["hook.post"]["why"])

    def test_packages_off_drops_cook_tools_not_yours(self):
        f = python_hybrid()
        f["custom"]["commands"]["typecheck"] = "mypy ."
        rows = rows_by(cp.build_rows(f, cp.flags_to_choices(["packages"], [], {"api": None})))
        self.assertEqual(rows["types"]["choice"], "KEEP")       # yours: no cook packages needed
        self.assertEqual((rows["lint"]["choice"], rows["lint"]["droppedBy"]), ("OFF", "packages"))

    def test_guard_needs_pre(self):
        rows = rows_by(cp.build_rows(go_custom(), cp.flags_to_choices(["hook.pre"], [], {"svc": None})))
        self.assertEqual(rows["guard.configs"]["droppedBy"], "hook.pre")


class AskCap(unittest.TestCase):
    def many(self) -> dict:
        f = python_hybrid()
        f["differences"] = [{"diffKey": f"pyproject.toml#S{n}", "piece": "lint", "severity": sev,
                             "text": f"rule S{n} off", "file": "pyproject.toml", "line": n, "useCook": True}
                            for n, sev in enumerate(["clash", "security", "correctness", "security", "security",
                                                     "correctness", "security"], start=100)]
        return f

    def test_cap_five_most_important_first(self):
        f = self.many()
        rows = cp.build_rows(f)
        d = cp.differences_rows(f, rows)
        asks = [x for x in d["ask"] if x["ask"]]
        ask_rows = [r for r in rows if r["choice"] == "ASK"]
        self.assertEqual(len(asks) + len(ask_rows), 5)
        self.assertEqual(sorted(x["severity"] for x in asks), ["correctness"] + ["security"] * 4)
        self.assertEqual(sum(1 for x in d["report"] if x["overCap"]), 2)
        post = rows_by(rows)["hook.post"]
        self.assertEqual((post["choice"], post["by"]), ("KEEP", "cap"))   # ask-first ranks last
        self.assertIn("status --differences", post["why"])

    def test_cap_is_per_setup(self):
        built = cp.build_all([self.many(), web_fresh()])
        total = sum(1 for b in built for x in b["differences"]["ask"] if x["ask"])
        total += sum(1 for b in built for r in b["rows"] if r["choice"] == "ASK")
        self.assertEqual(total, 5)

    def test_labels_tie_to_row_numbers(self):
        f = python_hybrid()
        rows = cp.build_rows(f)
        d = cp.differences_rows(f, rows)
        self.assertEqual(d["ask"][0]["label"], "2a")
        self.assertEqual(d["ask"][0]["id"], "api:2a")
        self.assertEqual(d["report"][0]["severity"], "style")

    def test_use_cook_answers_a_difference(self):
        f = python_hybrid()
        ch = cp.flags_to_choices([], ["pyproject.toml#S608"], {"api": None})
        self.assertEqual(cp.validate_choices(ch, {"api": f}), [])
        rows = cp.build_rows(f, ch)
        d = cp.differences_rows(f, rows, ch)
        self.assertEqual(d["ask"][0]["answer"], "use cook's")
        self.assertEqual(cp.selected(rows, d)["use_cook"], ["pyproject.toml#S608"])

    def test_use_cook_answers_ask_row(self):
        rows = rows_by(cp.build_rows(web_fresh(), cp.flags_to_choices([], ["packages.swap"], {".": None})))
        self.assertEqual(rows["packages.swap"]["choice"], "ADD")


class Prefs(unittest.TestCase):
    def test_pref_off_and_evidence(self):
        f = python_hybrid()
        f["prefs"] = [{"part": "*", "piece": "hook.stop", "want": "off", "source": "CLAUDE.md:12",
                       "text": "never run checks at end of turn"}]
        r = rows_by(cp.build_rows(f))["hook.stop"]
        self.assertEqual((r["choice"], r["by"]), ("OFF", "pref"))
        self.assertIn('CLAUDE.md:12 "never run checks at end of turn"', r["why"])

    def test_pref_tool_name(self):
        f = python_hybrid()
        f["custom"]["candidates"] = {"typecheck": ["pyright", "mypy ."]}
        f["prefs"] = [{"part": "api", "piece": "types", "want": "mypy", "source": "AGENTS.md:4", "text": "use mypy"}]
        r = rows_by(cp.build_rows(f))["types"]
        self.assertEqual((r["choice"], r["option"]), ("KEEP", "yours:mypy"))

    def test_pref_for_other_part_ignored(self):
        f = python_hybrid()
        f["prefs"] = [{"part": "web", "piece": "hook.stop", "want": "off", "source": "x"}]
        self.assertEqual(rows_by(cp.build_rows(f))["hook.stop"]["choice"], "ADD")

    def test_pref_cannot_turn_floor_off(self):
        f = python_hybrid()
        f["prefs"] = [{"part": "*", "piece": "floor.subprocess-needs-timeout", "want": "off",
                       "source": "CLAUDE.md:7", "text": "no timeouts rule"}]
        r = rows_by(cp.build_rows(f))["floor.subprocess-needs-timeout"]
        self.assertEqual(r["choice"], "ADD")
        self.assertIn("can't turn off the security floor", r["why"])

    def test_user_can_turn_floor_off_by_exact_name(self):
        ch = cp.flags_to_choices(["api:floor.subprocess-needs-timeout"], [], {"api": None})
        self.assertEqual(cp.validate_choices(ch, {"api": python_hybrid()}), [])
        r = rows_by(cp.build_rows(python_hybrid(), ch))["floor.subprocess-needs-timeout"]
        self.assertEqual((r["choice"], r["by"]), ("OFF", "user"))
        bad = cp.flags_to_choices(["api:floor.subprocess"], [], {"api": None})
        errs = cp.validate_choices(bad, {"api": python_hybrid()})
        self.assertTrue(any("unknown piece 'floor.subprocess'" in e and "exact name" in e for e in errs))


class Choices(unittest.TestCase):
    def facts(self):
        return {"api": python_hybrid(), ".": web_fresh()}

    def test_flags_to_choices(self):
        ch = cp.flags_to_choices(["lint,hook.stop", "api:floor.subprocess-needs-timeout"], ["k"],
                                 {"api": None, ".": "web", "svc": "skip"})
        self.assertEqual(ch["parts"]["api"]["pieces"],
                         {"lint": "off", "hook.stop": "off", "floor.subprocess-needs-timeout": "off"})
        self.assertEqual(ch["parts"]["."]["pieces"], {"lint": "off", "hook.stop": "off"})
        self.assertEqual(ch["parts"]["."]["start"], "web")
        self.assertEqual(ch["parts"]["svc"], "skip")
        self.assertEqual(ch["useCook"], ["k"])

    def test_merge_flags_win(self):
        base = {"choicesVersion": 1, "mode": "custom", "parts": {"api": {"start": "hybrid", "rest": "blank",
                                                                         "pieces": {"lint": "yours:ruff"}}}}
        over = cp.flags_to_choices(["api:lint"], ["x"], {"api": None})
        m = cp.merge_choices(base, over)
        self.assertEqual(m["parts"]["api"]["pieces"]["lint"], "off")
        self.assertEqual(m["parts"]["api"]["rest"], "blank")
        self.assertEqual(m["useCook"], ["x"])

    def test_validation_errors_all_listed(self):
        bad = {"choicesVersion": 2, "mode": "weird",
               "parts": {"nope": {}, "api": {"start": "web", "rest": "some",
                                             "pieces": {"lint": "cook:eslint", "zzz": "on", "format": "other",
                                                        "tests": "other"},
                                             "other": {"tests": {"command": "pytest -q", "file": "pytest -q"}}}},
               "useCook": ["pyproject.toml#nope"]}
        errs = cp.validate_choices(bad, self.facts())
        text = "\n".join(errs)
        for needle in ("choicesVersion", "mode must be", "unknown part 'nope'", "start 'web' doesn't fit",
                       "rest must be", "unknown option 'cook:eslint'", "unknown piece 'zzz'",
                       "format is 'other' but other.format.command is missing", "must contain {file}",
                       "unknown difference"):
            self.assertIn(needle, text)
        self.assertEqual(cp.validate_choices("{not json", self.facts())[0][:8], "bad JSON")

    def test_use_cook_on_unchangeable(self):
        f = python_hybrid()
        f["differences"][0]["useCook"] = False
        errs = cp.validate_choices({"choicesVersion": 1, "parts": {}, "useCook": ["pyproject.toml#S608"]},
                                   {"api": f})
        self.assertIn("pyproject.toml:41 by hand", errs[0])

    def test_apply_choices(self):
        ch = {"choicesVersion": 1, "mode": "custom",
              "parts": {"api": {"start": "hybrid", "rest": "blank",
                                "pieces": {"types": "cook:ty", "lint": "other", "hook.post": "on"},
                                "other": {"lint": {"command": "ruff check --select ALL .",
                                                   "file": "ruff check --select ALL {file}"}}}}}
        rows, errs = cp.apply_choices(python_hybrid(), ch)
        self.assertEqual(errs, [])
        r = rows_by(rows)
        self.assertEqual(r["types"]["choice"], "ADD")
        self.assertEqual((r["lint"]["option"], r["lint"]["note"]), ("other", cp.D7_NOTE))
        self.assertEqual(r["tests"]["by"], "blank")
        self.assertEqual(r["hook.post"]["choice"], "ADD")
        self.assertEqual(r["floor.no-such"]["choice"] if "floor.no-such" in r else "ADD",
                         "ADD")
        self.assertEqual(r["floor.subprocess-shell-true"]["choice"], "ADD")   # D1: blank never drops floor
        sel = cp.selected(rows)
        self.assertEqual(sel["other"]["lint"]["file"], "ruff check --select ALL {file}")
        self.assertIn("tests", sel["off"])
        self.assertIn("types", sel["pieces_on"])
        rows2, errs2 = cp.apply_choices(python_hybrid(), "{bad")
        self.assertTrue(errs2 and rows2)

    def test_skip_part(self):
        ch = cp.flags_to_choices([], [], {"api": "skip"})
        self.assertEqual(cp.build_rows(python_hybrid(), ch), [])
        built = cp.build_all([python_hybrid()], ch)
        self.assertEqual(built[0]["start"], "skip")
        self.assertEqual(cp.render_table([], python_hybrid(), 80, start="skip"), ["api/  skipped (your pick)"])

    def test_blank_start(self):
        ch = {"choicesVersion": 1, "mode": "custom", "parts": {"api": {"start": "blank", "pieces": {"lint": "yours:ruff"}}}}
        self.assertEqual(cp.validate_choices(ch, {"api": python_hybrid()}), [])
        r = rows_by(cp.build_rows(python_hybrid(), ch))
        self.assertEqual(r["lint"]["choice"], "KEEP")
        self.assertEqual(r["types"]["choice"], "OFF")
        self.assertEqual(r["hook.stop"]["choice"], "OFF")
        self.assertTrue(all(r[p]["choice"] == "ADD" for p in r if p.startswith("floor.")))

    def test_lock_off_stays_off_and_custom_never_adds(self):
        f = python_hybrid()
        f["lockPart"] = {"off": ["hook.stop"], "setupMode": "recommended"}
        self.assertEqual(rows_by(cp.build_rows(f))["hook.stop"]["choice"], "OFF")
        f["lockPart"] = {"setupMode": "custom", "start": "hybrid", "off": [],
                         "pieces": {"types": {"choice": "ADD", "option": "cook:ty"}}}
        r = rows_by(cp.build_rows(f))
        self.assertEqual(r["types"]["choice"], "ADD")
        self.assertEqual((r["skill"]["choice"], r["skill"]["by"]), ("OFF", "custom"))

    def test_v1_lock_reads_as_default(self):
        f = python_hybrid()
        f["lockPart"] = {"stack": "python", "root": "api"}
        self.assertEqual(cp.build_rows(f), cp.build_rows(python_hybrid()))


class Menu(unittest.TestCase):
    def test_shape_and_rounds(self):
        facts = [python_hybrid(), web_fresh(), go_custom(), swift_xcode(), react_native()]
        menu = cp.build_menu(facts, "/abs/repo")
        self.assertEqual(menu["menuVersion"], 1)
        self.assertEqual(len(menu["parts"]), 5)
        for part in menu["parts"]:
            self.assertEqual(sum(1 for s in part["starts"] if s["recommended"]), 1)
            for step in part["steps"]:
                self.assertLessEqual(len(step["shown"]), 4)
                self.assertTrue(set(step["shown"]) <= {o["id"] for o in step["options"]})
                if step["step"] == "pieces" and not step["unavailable"]:
                    self.assertEqual(sum(1 for o in step["options"] if o.get("recommended")), 1, step)
        for rnd in menu["rounds"]:
            self.assertLessEqual(len(rnd["pieces"]), 4)
            if rnd["part"] is not None:
                self.assertEqual(rnd["rest"], "recommended")
        self.assertEqual(menu["rounds"][0]["pieces"], ["parts"])
        api = menu["parts"][0]
        self.assertEqual(api["recommended"]["start"], "hybrid")
        types = next(s for s in api["steps"] if s["piece"] == "types")
        self.assertEqual(types["options"][0]["id"], "cook:ty")
        self.assertTrue(types["options"][0]["recommended"])
        lint = next(s for s in api["steps"] if s["piece"] == "lint")
        self.assertIn("hook.post", lint["dependents"])
        floor = next(s for s in api["steps"] if s["piece"] == "floor.subprocess-needs-timeout")
        self.assertEqual(floor["evidence"], ["jobs.py:12"])
        post = next(s for s in api["steps"] if s["piece"] == "hook.post")
        self.assertEqual(post["yours"], ["PostToolUse: ruff check $FILE"])
        rn = menu["parts"][4]
        self.assertNotIn("web", [s["id"] for s in rn["starts"]])
        self.assertFalse([o for s in rn["steps"] for o in s["options"] if o.get("kind") == "cook"])

    def test_overflow_folds_into_other(self):
        f = python_hybrid()
        f["custom"]["candidates"] = {"typecheck": ["mypy .", "pyright", "make typecheck", "task types"]}
        menu = cp.build_menu([f])
        types = next(s for s in menu["parts"][0]["steps"] if s["piece"] == "types")
        self.assertGreater(len(types["options"]), 4)
        self.assertEqual(types["shown"][-2:], ["other", "off"])
        self.assertIn("cook:ty", types["shown"])

    def test_unavailable_and_current(self):
        f = swift_xcode()
        f["lockPart"] = {"setupMode": "custom", "start": "custom", "off": ["hook.stop"],
                         "pieces": {"lint": {"choice": "KEEP", "option": "yours:swiftlint"}}}
        part = cp.build_menu([f])["parts"][0]
        tests = next(s for s in part["steps"] if s["piece"] == "tests")
        self.assertIn("no test command", tests["unavailable"])
        self.assertEqual(part["current"]["pieces"], {"lint": "yours:swiftlint"})
        self.assertEqual(part["current"]["off"], ["hook.stop"])

    def test_menu_answers_validate(self):
        f = python_hybrid()
        part = cp.build_menu([f])["parts"][0]
        pieces = {s["piece"]: s["options"][0]["id"] for s in part["steps"]}
        ch = {"choicesVersion": 1, "mode": "custom", "parts": {"api": {"start": "hybrid", "pieces": pieces}}}
        self.assertEqual(cp.validate_choices(ch, {"api": f}), [])


class Render(unittest.TestCase):
    def test_widths(self):
        facts = [python_hybrid(), web_fresh(), go_custom(), swift_xcode(), react_native()]
        for width in (60, 80, 120, 200):
            for f in facts:
                rows = cp.build_rows(f)
                lines = cp.render_table(rows, f, width)
                for ln in lines:
                    self.assertLessEqual(len(ln), width, f"{width} {f['root']}: {ln!r}")
                header = next(ln for ln in lines if ln.lstrip().startswith("#"))
                self.assertEqual("Yours today" in header, width >= 200 or (width >= 120 and f["root"] != "api"
                                                                         and f["root"] != "."), (width, header))
                for r in rows:   # every piece id is printed whole (users type it)
                    self.assertTrue(any(f"  {r['piece']}" in ln for ln in lines), (width, r["piece"]))

    def test_draft_layout(self):
        f = python_hybrid()
        lines = cp.render_table(cp.build_rows(f), f, 200)
        self.assertTrue(lines[0].startswith("api/  (python)   Recommended: hybrid — keep your Ruff"))
        self.assertEqual(lines[1], "")
        self.assertEqual(lines[2].split(), ["#", "Piece", "cook", "recommends", "Yours", "today", "Issues",
                                            "Choice", "Why"])
        text = "\n".join(lines)
        self.assertIn(" Differences worth your call (cook will not change these unless you say so):", text)
        self.assertIn(" 2a  lint: your config turns off S608 (SQL injection). cook recommends on.   [keep yours]", text)
        self.assertIn("1 style difference listed, never asked", text)
        self.assertNotIn("\x1b", text)
        row1 = lines[3]
        self.assertTrue(row1.startswith("  1  types"))
        col = lines[2].index("Choice")
        self.assertEqual(row1[col:col + 3], "ADD")

    def test_why_wraps_under_row_when_narrow(self):
        f = python_hybrid()
        lines = cp.render_table(cp.build_rows(f), f, 60)
        i = next(i for i, ln in enumerate(lines) if ln.startswith("  1  types"))
        self.assertTrue(lines[i + 1].startswith("      ") and "nothing" in lines[i + 1] or "installs" in lines[i + 1])

    def test_summary(self):
        f = python_hybrid()
        rows = cp.build_rows(f, cp.flags_to_choices(["hook.stop", "api:floor.subprocess-shell-true"], [],
                                                    {"api": None}))
        out = cp.render_summary({"api": rows})
        self.assertIn("Off in api/: security rule floor.subprocess-shell-true (by you), hook.stop (by you)", out)
        self.assertIn("cook's rules would flag 214 issues in your existing code: 210 from 3 rules.", out)
        cands = [ln for ln in out if "candidate to turn off" in ln]
        self.assertEqual(len(cands), 2)                 # S608 120 (≥50), E501 60 (≥50); F401 30 is neither
        self.assertTrue(cands[0].strip().startswith("S608"))
        self.assertEqual(cp.render_summary(rows), out)  # flat list works too

    def test_rows_json_and_render_all(self):
        facts = [python_hybrid(), web_fresh()]
        data = cp.rows_json(facts)
        json.dumps(data)
        self.assertEqual(data["rowsVersion"], 1)
        self.assertEqual([p["root"] for p in data["parts"]], ["api", "."])
        self.assertEqual(data["parts"][0]["rows"], cp.build_all(facts)[0]["rows"])
        text = cp.render_all(facts, width=100)
        self.assertTrue(any(ln.startswith("./  (web)") for ln in text))


class Selected(unittest.TestCase):
    def test_selected(self):
        rows = cp.build_rows(web_fresh(), cp.flags_to_choices(["hook.stop"], [], {".": None}))
        sel = cp.selected(rows)
        self.assertIn("types", sel["pieces_on"])
        self.assertEqual(sel["off"], ["hook.stop"])
        self.assertEqual(sel["offBy"], {"hook.stop": "user"})
        self.assertEqual(sel["ask"], ["packages.swap"])
        self.assertNotIn("packages.swap", sel["pieces_on"])
        self.assertEqual(sel["options"]["types"], "cook:tsc")


class Pure(unittest.TestCase):
    def test_no_subprocess_or_writes(self):
        src = (COOK_ROOT / "scripts" / "cook_pieces.py").read_text(encoding="utf-8")
        for bad in ("import subprocess", "write_text", "open(", "os.system", ".unlink(", "mkdir("):
            self.assertNotIn(bad, src)

    def test_inputs_not_mutated(self):
        f = python_hybrid()
        before = copy.deepcopy(f)
        cp.build_menu([f])
        cp.rows_json([f])
        self.assertEqual(f, before)


if __name__ == "__main__":
    unittest.main(verbosity=1)
