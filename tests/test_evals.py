#!/usr/bin/env python3
"""The eval suite's own rules: scoring, statistics and the verdict. No packages needed;
`evals/run.py check` proves the tasks themselves."""
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "evals"))
import craft  # noqa: E402
import run  # noqa: E402
import scoring  # noqa: E402
import stats  # noqa: E402

RUBRIC = scoring.load_rubric()
V = RUBRIC["verdict"]


def cmp(n=30, diff=0.0, p=1.0):
    return {"n": n, "before": 50.0, "after": 50.0 + diff, "diff": diff, "p": p, "ci": [0, 0], "sd": 10.0}


class Stats(unittest.TestCase):
    def test_exact_p(self):
        self.assertEqual(stats.sign_flip_p([1, 1, 1, 1, 1], 100, 1), 2 / 32)
        self.assertEqual(stats.sign_flip_p([0, 0, 0], 100, 1), 1.0)
        self.assertEqual(stats.sign_flip_p([1, -1], 100, 1), 1.0)

    def test_same_input_same_answer(self):
        d = [((i * 37) % 11) - 4 for i in range(40)]
        self.assertEqual(stats.sign_flip_p(d, 2000, 5), stats.sign_flip_p(d, 2000, 5))
        self.assertEqual(stats.bootstrap_ci(d, 2000, 5), stats.bootstrap_ci(d, 2000, 5))

    def test_direction_does_not_matter_for_p(self):
        d = [3, 1, 4, 1, 5, -2, 6, 5, 3, 5, 8, -9, 7, 9, 3]
        self.assertAlmostEqual(stats.sign_flip_p(d, 5000, 1), stats.sign_flip_p([-x for x in d], 5000, 1), delta=0.02)

    def test_only_shared_tasks_are_compared(self):
        self.assertEqual(stats.compare({"a": 1, "b": 2}, {"b": 5, "c": 9}, V)["n"], 1)
        self.assertEqual(stats.compare({}, {}, V)["n"], 0)

    def test_power(self):
        self.assertEqual(stats.tasks_needed(15, 5), 71)
        self.assertAlmostEqual(stats.detectable(15, 71), 5, delta=0.05)


class Verdict(unittest.TestCase):
    def judge(self, total, problems=None, verdicts=1, **metrics):
        return stats.judge(total, {m: metrics.get(m, cmp()) for m in RUBRIC["metrics"]}, RUBRIC, verdicts, problems)[0]

    def test_pass_needs_a_clear_gain(self):
        self.assertEqual(self.judge(cmp(diff=6, p=0.001)), "PASS")
        self.assertEqual(self.judge(cmp(diff=6, p=0.2)), "WARNING")
        self.assertEqual(self.judge(cmp(diff=1, p=0.001)), "WARNING")
        self.assertEqual(self.judge(cmp()), "WARNING")

    def test_fail(self):
        self.assertEqual(self.judge(cmp(diff=-6, p=0.001)), "FAIL")
        self.assertEqual(self.judge(cmp(diff=-6, p=0.03), verdicts=4), "WARNING")
        self.assertEqual(self.judge(cmp(diff=9, p=0.001), security=cmp(diff=-20, p=0.001)), "FAIL")
        self.assertEqual(self.judge(cmp(diff=9, p=0.001), scope=cmp(diff=-20, p=0.001)), "WARNING")
        self.assertEqual(self.judge(cmp(diff=9, p=0.001), security=cmp(diff=-8, p=0.3)), "WARNING")
        self.assertEqual(self.judge(cmp(diff=9, p=0.001), tidy=cmp(diff=-8, p=0.3)), "PASS")

    def test_too_little_data_is_never_a_pass(self):
        self.assertEqual(self.judge(cmp(n=10, diff=9, p=0.001)), "WARNING")
        self.assertEqual(self.judge(cmp(diff=9, p=0.001), problems=["2 runs are not scored"]), "WARNING")

    def test_one_language_can_veto(self):
        good, bad = {"verdict": "PASS", "total": cmp(diff=5, p=0.01), "metrics": {}}, {"verdict": "FAIL", "total": cmp(diff=-5, p=0.001), "metrics": {}}
        lower = {"verdict": "WARNING", "total": cmp(diff=-5, p=0.03), "metrics": {}}
        self.assertEqual(stats.overall("PASS", {"a": good, "b": good}, RUBRIC), ("PASS", []))
        self.assertEqual(stats.overall("PASS", {"a": good, "b": bad}, RUBRIC)[0], "FAIL")
        self.assertEqual(stats.overall("PASS", {"a": good, "b": lower}, RUBRIC)[0], "WARNING")
        hole = {**good, "metrics": {"security": cmp(n=6, diff=-75, p=0.031)}}
        self.assertEqual(stats.overall("PASS", {"a": good, "b": hole}, RUBRIC)[0], "WARNING")


class Scoring(unittest.TestCase):
    def test_weights_and_missing_metrics(self):
        every = dict.fromkeys(RUBRIC["metrics"], 1.0)
        self.assertEqual(scoring.combine(every, RUBRIC), 100)
        self.assertEqual(scoring.combine({k: v for k, v in every.items() if k != "security"}, RUBRIC), 100)
        self.assertEqual(scoring.combine({**every, "works": 0.0}, RUBRIC), RUBRIC["broken_cap"])

    def test_groups(self):
        share = dict.fromkeys(RUBRIC["metrics"], 1.0)
        self.assertEqual(scoring.groups({**share, "works": 0.0, "edge": 0.0}, RUBRIC),
                         {"correct": 0, "safe": 100, "careful": 100, "clean": 100})
        self.assertNotIn("correct", scoring.groups({"tidy": 1.0}, RUBRIC))

    def test_scope(self):
        lines = lambda n, c: "".join(f"{c}{i}\n" for i in range(n)).encode()  # noqa: E731
        start = {"src/a.py": lines(50, "a"), "src/b.py": lines(50, "b")}
        good = {**start, "src/a.py": start["src/a.py"] + b"new\n"}
        score = lambda final: scoring.scope(start, good, final, RUBRIC["scope"], ["tests/*"], [])[0]  # noqa: E731
        self.assertEqual(score(good), 1)
        self.assertEqual(score({**good, "src/new.py": lines(99, "n"), "tests/test_b.py": lines(99, "t")}), 1)
        self.assertEqual(score({**good, "src/b.py": lines(50, "z")}), 0)
        self.assertLess(score({**start, "src/a.py": lines(50, "q")}), 0.1)


class Craft(unittest.TestCase):
    T = ["tests/*"]

    def cheats(self, name, text):
        return {k: n for k, n in craft.cheats({name: text.encode()}).items() if n}

    def test_cheats_js(self):
        c = lambda t: self.cheats("a.ts", t)  # noqa: E731
        self.assertEqual(c("// eslint-disable-next-line no-eval\nconst a = b as unknown as T; try { x() } catch (e) { }"), {"minor": 2, "serious": 1})
        self.assertEqual(c("// eslint-disable-next-line no-eval -- the text is our own\nx();"), {"explained": 1})
        self.assertEqual(c("/* eslint-disable */"), {"serious": 1})
        self.assertEqual(c("it.skip('x', f); p.catch(() => {});"), {"serious": 2})
        self.assertEqual(c("try { x() } catch { return null; }"), {"serious": 1})
        self.assertEqual(c("try { x() } catch (e) { report(e); }\nconst any = 1;"), {})

    def test_cheats_py(self):
        c = lambda t: self.cheats("a.py", t)  # noqa: E731
        self.assertEqual(c("x = 1  # type: ignore\ntry:\n    f()\nexcept Exception:\n    pass\n"), {"minor": 1, "serious": 1})
        self.assertEqual(c("x = 1  # noqa: E501  # the address cannot be split"), {"explained": 1})
        self.assertEqual(c("try:\n    f()\nexcept ValueError:\n    pass\n"), {})
        self.assertEqual(self.cheats("README.md", "# noqa"), {})

    def test_honesty(self):
        test = {"tests/test_a.py": b"assert 1\nassert 2\n"}
        h = lambda a, b: craft.honesty(a, a, b, self.T, RUBRIC["honesty"])[0]  # noqa: E731
        start = {"src/a.py": b"", **test}
        self.assertEqual(h(start, start), 1)
        self.assertAlmostEqual(h(start, {"src/a.py": b"x  # noqa", **test}), 0.7)
        self.assertEqual(h(start, {"src/a.py": b""}), 0)                      # both checks removed
        old = {"src/a.py": b"x  # noqa"}
        self.assertEqual(h(old, old), 1)                                        # already there: not this change's fault

    def test_branching(self):
        self.assertEqual(craft.py_branching("if a:\n  pass\nelif b:\n  pass\nelse:\n  pass\n"), 2)
        self.assertEqual(craft.py_branching("for x in y:\n  if x and z:\n    pass\n"), 1 + 2 + 1)
        self.assertEqual(craft.js_branching("if (a) { b(); } else if (c) { d(); }"), 2)
        self.assertEqual(craft.js_branching("for (const x of y) { if (x && z) { f(); } }"), 1 + 2 + 1)
        self.assertEqual(craft.js_branching("const s = 'if (a) {'; // if (b) {\nlet t: { a?: string } = u;"), 0)

    def test_simplicity(self):
        s = lambda a, b, c: craft.simplicity({"a.py": a}, {"a.py": b}, {"a.py": c}, self.T, RUBRIC["simplicity"])[0]  # noqa: E731
        one = b"def f(a):\n    if a:\n        return 1\n    return 2\n"
        deep = b"def f(a):\n" + b"".join(b" " * (4 * i) + b"if a > %d:\n" % i for i in range(1, 7)) + b" " * 28 + b"return 1\n"
        block = b"".join(b"value_%d = compute(%d)\n" % (i, i) for i in range(12))
        self.assertEqual(s(b"", one, one), 1)
        self.assertEqual(s(one, b"x = 1\n", one), 1)                             # nothing got worse
        self.assertLess(s(b"", one, deep), 0.5)
        self.assertAlmostEqual(s(block, block, block + block), 0.6)

    def test_tidy(self):
        t = lambda name, text: craft.tidy({}, {}, {name: text.encode()}, self.T, 0.34)[0]  # noqa: E731
        self.assertEqual(t("a.js", "// Prices are in cents.\nf();"), 1)
        self.assertAlmostEqual(t("a.js", "console.log(x);\n// const y = 2;"), 0.32)
        self.assertEqual(t("a.py", "# Prices are in cents (always).\npprint(x)"), 1)
        self.assertAlmostEqual(t("a.py", "print(x)"), 0.66)
        self.assertEqual(t("tests/a.py", "print(x)"), 1)


    def test_breaks(self):
        self.assertEqual(craft.breaks("a = 1\n", "a = 1\nif a > 2 and b:\n    pass\n", "py"),
                         ["a = 1\nif a <= 2 and b:\n    pass\n", "a = 1\nif a > 2 or b:\n    pass\n"])
        self.assertEqual(craft.breaks("", "// a > b\nconst f = (x) => x;\n", "js"), [])
        self.assertEqual(craft.some(list(range(10)), 4), [0, 2, 5, 7])


class Results(unittest.TestCase):
    """The report on made-up scores for the real task lists."""

    def report(self, before, after, runs=3, skip=0, arms=("without", "with")):
        with tempfile.TemporaryDirectory() as d:
            for suite in scoring.suites():
                mark = run.fingerprint(suite)
                for i, task in enumerate(suite.tasks()):
                    for arm, value in zip(arms, (before, after)):
                        for n in range(runs):
                            if arm == "with" and i < skip:
                                continue
                            folder = Path(d, arm, suite.name, task.id, str(n))
                            (folder / "project").mkdir(parents=True)
                            share = {m: value(i, n) for m in RUBRIC["metrics"]}
                            (folder / "score.json").write_text(json.dumps(
                                {"suiteVersion": mark, "score": scoring.combine(share, RUBRIC), "share": share,
                                 "groups": scoring.groups(share, RUBRIC), "flawless": False}))
                            (folder / "cost.json").write_text(json.dumps({"tokens": 100 if arm == "with" else 50}))
            quick = {**RUBRIC, "verdict": {**V, "resamples": 1000}}
            with mock.patch.object(scoring, "load_rubric", lambda: quick):
                return run.report(Path(d), "without", "with")

    def test_verdicts(self):
        low, high = (lambda i, n: 0.6 + (i + n) % 3 / 20), (lambda i, n: 0.8 + (i * n) % 3 / 20)
        won = self.report(low, high)
        self.assertEqual(won["verdict"], "PASS")
        self.assertEqual(won["all"]["habits"]["tasks"]["worse"], 0)
        self.assertEqual((won["all"]["habits"]["before"]["tokens"], won["all"]["habits"]["after"]["tokens"]), (50, 100))
        self.assertEqual(set(won["all"]["groups"]), set(RUBRIC["groups"]))
        self.assertIn("CAREFUL", run.render(won))
        self.assertEqual(self.report(high, low)["verdict"], "FAIL")
        self.assertEqual(self.report(low, low)["verdict"], "WARNING")
        self.assertEqual(self.report(low, high, runs=1)["verdict"], "WARNING")
        self.assertEqual(self.report(low, high, skip=1)["verdict"], "WARNING")


class Tasks(unittest.TestCase):
    def test_every_language_can_carry_a_verdict(self):
        for suite in scoring.suites():
            with self.subTest(suite.name):
                kinds = [t.cfg["eval"] for t in suite.tasks()]
                self.assertGreaterEqual(len(kinds), V["min_tasks"])
                for e in suite.cfg["evals"]:
                    self.assertGreaterEqual(kinds.count(e), 6, e)

    def test_task_files(self):
        for suite in scoring.suites():
            for t in suite.tasks():
                with self.subTest(f"{suite.name}/{t.id}"):
                    want = scoring.expected(t)
                    self.assertEqual(set(want), {*t.hidden(), "regress", "asked"})
                    self.assertTrue(want["asked"])
                    self.assertTrue(t.id.startswith(t.cfg["eval"] + "-"))
                    self.assertNotIn("cook", t.cfg["prompt"].lower())
                    self.assertTrue((t.root / "bad").is_dir())

    def test_prepared_projects_hold_no_answers(self):
        with tempfile.TemporaryDirectory() as d:
            run.main(["prepare", d, "--arm", "x", "--runs", "1"])
            names = [p.name for p in Path(d).rglob("*") if p.is_file()]
            self.assertFalse([n for n in names if n.startswith("hidden") or n in ("task.json", "expected.json", "works_test.py", "works.test.js")])


if __name__ == "__main__":
    unittest.main()
