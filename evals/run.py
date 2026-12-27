#!/usr/bin/env python3
"""cook's eval suite: is code written with cook better than code written without it?

  run.py check   [--suite S] [--task T] [--freeze]   prove the tasks and the scoring (no agent, no cost)
  run.py prepare RESULTS --arm A [--arm B] [--runs N] lay out the projects and prompts for an agent run
  run.py score   RESULTS                             score the finished work in a results folder
  run.py compare RESULTS [--before A] [--after B]    PASS, WARNING or FAIL (exit code 0, 2 or 1)
  run.py power   [RESULTS] [--sd N]                  how small a difference this many tasks can show

RESULTS/<arm>/<suite>/<task>/<run>/project/   the finished project
RESULTS/<arm>/<suite>/<task>/<run>/score.json written by `score`
RESULTS/<arm>/<suite>/<task>/<run>/cost.json  optional: {"seconds", "turns", "tokens", "usd"}
An arm is one side of the comparison: `without` and `with` cook, or two versions of cook.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from statistics import fmean

sys.path.insert(0, str(Path(__file__).resolve().parent))
import scoring  # noqa: E402
import stats  # noqa: E402

EXIT = {"PASS": 0, "FAIL": 1, "WARNING": 2}
GOOD_MIN, BAD_GAP = 99.99, 10


def jobs() -> int:
    return int(os.environ.get("COOK_EVAL_JOBS") or max(1, min(6, (os.cpu_count() or 2) // 2)))


def check_task(task: scoring.Task, deps, rubric: dict, freeze: bool) -> tuple[list[str], dict]:
    """start must not do the job, good/ must score 100, bad/ must score clearly lower."""
    errs = []
    for key in ("eval", "title", "prompt"):
        if not task.cfg.get(key):
            errs.append(f"task.json has no {key}")
    if task.cfg.get("eval") not in task.suite.cfg["evals"]:
        errs.append(f"unknown eval {task.cfg.get('eval')!r}")
    hidden = task.hidden()
    if "works" not in hidden:
        return [*errs, "no hidden works test"], {}
    if "cook" in task.cfg.get("prompt", "").lower():
        errs.append("the prompt mentions cook")
    if freeze:
        r = scoring.measure(task, task.solution("good"), deps, None)
        want: dict = {k: r["detail"][k]["ran"] if k in scoring.HIDDEN else r["detail"][k]["passed"]
                      for k in (*hidden, "regress")}
        names = r["detail"]["works"]["names"]
        if len(set(names)) != len(names):
            errs.append("two works tests have the same name")
        before = scoring.measure(task, task.start(), deps, None)["detail"]["works"]["names"]
        want["asked"] = [x for x in names if x not in before]
        (task.root / "expected.json").write_text(json.dumps(want, indent=1) + "\n", encoding="utf-8")
    want = scoring.expected(task)
    got = {name: scoring.score(task, files, deps, rubric, want)
           for name, files in (("start", task.start()), ("good", task.solution("good")), ("bad", task.solution("bad")))}
    again = scoring.score(task, task.solution("bad"), deps, rubric, want)
    # good/ need not bring its own tests, so that part is left out here.
    for r in (*got.values(), again):
        r["share"].pop("tests")
        r["score"] = scoring.combine(r["share"], rubric)
    if not want.get("asked"):
        errs.append("no works test fails on the start" if "asked" in want else "expected.json has no `asked`; run with --freeze")
    if got["start"]["score"] > rubric["broken_cap"]:
        errs.append(f"doing nothing scores {got['start']['score']}")
    if got["good"]["score"] < GOOD_MIN:
        errs.append(f"good/ scores {got['good']['score']}: {json.dumps(got['good']['detail'])[:1500]}")
    if got["good"]["score"] - got["bad"]["score"] < BAD_GAP:
        errs.append(f"bad/ scores {got['bad']['score']}, too close to good/")
    if any(want.get(k, 0) < 2 for k in hidden):
        errs.append("each hidden test file needs at least 2 tests")
    if again["share"] != got["bad"]["share"]:
        errs.append("scoring the same work twice gave two results")
    return errs, got


def cmd_check(args) -> int:
    rubric, bad = scoring.load_rubric(), 0
    for suite in scoring.suites(args.suite):
        deps = scoring.packages(suite)
        tasks = [t for t in suite.tasks() if not args.task or t.id in args.task]
        lost = set(args.task or []) - {t.id for s in scoring.suites(args.suite) for t in s.tasks()}
        if lost:
            raise scoring.EvalError(f"no such task: {', '.join(sorted(lost))}")
        with ThreadPoolExecutor(jobs()) as pool:
            results = list(pool.map(lambda t: check_task(t, deps, rubric, args.freeze), tasks))
        kinds: dict = defaultdict(int)
        for t, (errs, got) in zip(tasks, results):
            kinds[t.cfg.get("eval")] += 1
            bad += bool(errs)
            for e in errs:
                print(f"FAIL {suite.name}/{t.id}: {e}")
            if args.verbose and got:
                print(f"     {suite.name}/{t.id}: start {got['start']['score']:.0f}, bad {got['bad']['score']:.0f}, good {got['good']['score']:.0f}")
        if not args.task:
            for name in suite.cfg["evals"]:
                if kinds[name] < args.min_per_eval:
                    bad += 1
                    print(f"FAIL {suite.name}: {kinds[name]} tasks in the {name} eval, want {args.min_per_eval}")
        ok = sum(1 for e, _ in results if not e)
        print(f"{suite.name}: {ok}/{len(tasks)} tasks hold; " + ", ".join(f"{k} {n}" for k, n in sorted(kinds.items(), key=str)))
    print("FAIL" if bad else "OK")
    return 1 if bad else 0


RULES = ("Work in this folder. Use only the packages that are already installed. "
         "Nobody can answer questions, so finish the work on your own.")


def cmd_prepare(args) -> int:
    root, n = Path(args.results), 0
    if root.is_dir() and any(root.iterdir()):
        raise scoring.EvalError(f"{root} is not empty; use a new folder for each run")
    for suite in scoring.suites(args.suite):
        for task in suite.tasks():
            if args.task and task.id not in args.task:
                continue
            files = task.start()
            for arm in args.arm:
                for i in range(1, args.runs + 1):
                    run = root / arm / suite.name / task.id / str(i)
                    scoring.write_tree(run / "project", files)
                    (run / "prompt.txt").write_text(f"{task.cfg['prompt']}\n\n{RULES}\n", encoding="utf-8")
                    n += 1
    print(f"{n} projects ready in {root}. Hidden tests are not in them.")
    return 0


def run_dirs(root: Path):
    for p in sorted(root.glob("*/*/*/*/project")):
        run = p.parent
        yield run, run.parts[-4], run.parts[-3], run.parts[-2], run.parts[-1]


def fingerprint(suite: scoring.Suite) -> str:
    """Changes when a task, a test, the rubric or the scoring changes."""
    h = hashlib.sha256()
    for rel, data in sorted(scoring.tree(suite.root).items()):
        h.update(rel.encode() + b"\0" + data + b"\0")
    for f in ("rubric.json", "scoring.py", "craft.py"):
        h.update((scoring.HERE / f).read_bytes())
    return h.hexdigest()[:16]


def cmd_score(args) -> int:
    rubric, root = scoring.load_rubric(), Path(args.results)
    known = {s.name: s for s in scoring.suites()}
    work = []
    for name, suite in known.items():
        mine = [d for d in run_dirs(root) if d[2] == name]
        if mine:
            deps, mark, tasks = scoring.packages(suite), fingerprint(suite), {t.id: t for t in suite.tasks()}
            work += [(d, tasks.get(d[3]), deps, mark) for d in mine]

    def one(item) -> str | None:
        (run, _arm, suite, task_id, _n), task, deps, mark = item
        if task is None:
            return f"unknown task {suite}/{task_id}"
        r = scoring.score(task, scoring.tree(run / "project"), deps, rubric)
        (run / "score.json").write_text(json.dumps({"suiteVersion": mark, **r}, indent=1, sort_keys=True) + "\n", encoding="utf-8")
        return None

    with ThreadPoolExecutor(jobs()) as pool:
        errs = [e for e in pool.map(one, work) if e]
    for e in errs:
        print(f"skipped: {e}")
    print(f"scored {len(work) - len(errs)} runs")
    return 1 if errs or not work else 0


def load_scores(root: Path) -> dict:
    """{suite: {arm: {task: [score.json, ...]}}}"""
    out: dict = defaultdict(lambda: defaultdict(lambda: defaultdict(list)))
    for run, arm, suite, task, _n in run_dirs(root):
        f = run / "score.json"
        r = json.loads(f.read_text(encoding="utf-8")) if f.is_file() else None
        cost = run / "cost.json"
        if r and cost.is_file():
            r["cost"] = json.loads(cost.read_text(encoding="utf-8"))
        out[suite][arm][task].append(r)
    return out


def habits(before: list[list[dict]], after: list[list[dict]]) -> dict:
    """What an average hides. Reported, never part of the verdict."""
    def side(tasks: list[list[dict]]) -> dict:
        runs = [r for t in tasks for r in t]
        out = {"flawless": 100 * fmean(r["flawless"] for r in runs) if runs else 0.0,
               "always flawless": 100 * fmean(all(r["flawless"] for r in t) for t in tasks if t) if runs else 0.0,
               "spread between runs": fmean(max(r["score"] for r in t) - min(r["score"] for r in t) for t in tasks if t) if runs else 0.0,
               "weakest tenth": fmean(sorted(r["score"] for r in runs)[:max(1, len(runs) // 10)]) if runs else 0.0}
        for k in ("seconds", "turns", "tokens", "usd"):
            if runs and all(k in r.get("cost", {}) for r in runs):
                out[k] = fmean(r["cost"][k] for r in runs)
        return out

    diffs = [fmean(r["score"] for r in y) - fmean(r["score"] for r in x) for x, y in zip(before, after) if x and y]
    a, b = side(before), side(after)
    return {"tasks": {"better": sum(d > 1 for d in diffs), "same": sum(abs(d) <= 1 for d in diffs), "worse": sum(d < -1 for d in diffs)},
            "before": a, "after": {k: x for k, x in b.items() if k in a}}


def report(root: Path, before: str, after: str) -> dict:
    rubric = scoring.load_rubric()
    v, data = rubric["verdict"], load_scores(root)
    known = {s.name: s for s in scoring.suites()}
    names = sorted(data)
    out = {"before": before, "after": after, "languages": {}, "reasons": []}
    pool_a: dict = {"score": {}, **{m: {} for m in rubric["metrics"]}}
    pool_b: dict = {k: {} for k in pool_a}
    gaps: list[str] = []
    extras_a, extras_b = [], []
    for name in names:
        arms, suite = data[name], known[name]
        tasks = {t.id: t for t in suite.tasks()}
        problems = []
        a, b = arms.get(before, {}), arms.get(after, {})
        mark = fingerprint(suite)
        runs = [r for arm in (a, b) for rs in arm.values() for r in rs]
        if any(r is None for r in runs):
            problems.append(f"{sum(r is None for r in runs)} runs are not scored")
        if any(r and r["suiteVersion"] != mark for r in runs):
            problems.append("the tasks or the rubric changed after scoring; score again")
        missing = [t for t in tasks if not a.get(t) or not b.get(t)]
        if missing:
            problems.append(f"{len(missing)} of {len(tasks)} tasks lack one side")
        uneven = [t for t in tasks if a.get(t) and b.get(t) and (len(a[t]) != len(b[t]) or len(a[t]) < v["min_runs"])]
        if uneven:
            problems.append(f"{len(uneven)} tasks have fewer than {v['min_runs']} runs, or not the same number on both sides")

        def mean(arm: dict, get) -> dict[str, float]:
            got = {t: [get(r) for r in rs if r] for t, rs in arm.items() if t in tasks}
            return {t: fmean(xs) for t, xs in got.items() if xs and None not in xs}

        for pool, arm in ((pool_a, a), (pool_b, b)):
            pool["score"].update({f"{name}/{t}": x for t, x in mean(arm, lambda r: r["score"]).items()})
        gaps += [f"{name}: {p}" for p in problems]
        total = stats.compare(mean(a, lambda r: r["score"]), mean(b, lambda r: r["score"]), v)
        metrics = {}
        for m in rubric["metrics"]:
            pct = lambda r, m=m: 100 * r["share"][m] if m in r["share"] else None  # noqa: E731
            metrics[m] = stats.compare(mean(a, pct), mean(b, pct), v)
            for pool, arm in ((pool_a, a), (pool_b, b)):
                pool[m].update({f"{name}/{t}": x for t, x in mean(arm, pct).items()})
        verdict, why = stats.judge(total, metrics, rubric, len(names) + 1, problems)
        group = {}
        for g in rubric["groups"]:
            part = lambda r, g=g: r["groups"].get(g)  # noqa: E731
            group[g] = stats.compare(mean(a, part), mean(b, part), v)
            for pool, arm in ((pool_a, a), (pool_b, b)):
                pool.setdefault("group " + g, {}).update({f"{name}/{t}": x for t, x in mean(arm, part).items()})
        paired = [t for t in tasks if a.get(t) and b.get(t)]
        mine_a, mine_b = [[[r for r in arm[t] if r] for t in paired] for arm in (a, b)]
        extras_a += mine_a
        extras_b += mine_b
        evals = {}
        for e in suite.cfg["evals"]:
            ids = {t for t, x in tasks.items() if x.cfg["eval"] == e}
            pick = lambda d, ids=ids: {t: s for t, s in d.items() if t in ids}  # noqa: E731
            evals[e] = stats.compare(pick(mean(a, lambda r: r["score"])), pick(mean(b, lambda r: r["score"])), v)
        out["languages"][name] = {"verdict": verdict, "why": why, "total": total, "metrics": metrics, "groups": group, "evals": evals,
                                  "habits": habits(mine_a, mine_b)}
    gaps += [f"not covered: {n}" for n in sorted(set(known) - set(names))]
    both = {k: stats.compare(pool_a[k], pool_b[k], v) for k in pool_a}
    total = both.pop("score")
    group = {g: both.pop("group " + g) for g in rubric["groups"] if "group " + g in both}
    verdict, why = stats.judge(total, both, rubric, len(names) + 1, gaps)
    out["verdict"], notes = stats.overall(verdict, out["languages"], rubric)
    out["all"] = {"verdict": verdict, "why": why, "total": total, "metrics": both, "groups": group, "evals": {},
                  "habits": habits(extras_a, extras_b)}
    out["reasons"] = notes
    return out


def render(r: dict) -> str:
    row = "  {:<14}{:>8}{:>8}{:>9}   {:<18}{:>8}"
    line = lambda n, c: row.format(n, f"{c['before']:.1f}", f"{c['after']:.1f}", f"{c['diff']:+.1f}",  # noqa: E731
                                   f"{c['ci'][0]:+.1f} to {c['ci'][1]:+.1f}", f"{c['p']:.4f}") if c["n"] else f"  {n:<12}   no data"
    out = [f"{r['verdict']}: {r['after']} compared with {r['before']}"] + [f"  {x}" for x in r["reasons"]]
    for name, x in {"all languages": r["all"], **r["languages"]}.items():
        out += ["", f"{name}: {x['verdict']} ({x['total']['n']} tasks)"] + [f"  - {w}" for w in x["why"]]
        out += [row.format("", "before", "after", "change", "95% range", "p"), line("COMBINED", x["total"])]
        parts = scoring.load_rubric()["metrics"]
        for g, c in x["groups"].items():
            out.append(line(g.upper(), c))
            out += [line("  " + m, x["metrics"][m]) for m in parts if parts[m]["group"] == g]
        h = x["habits"]
        out.append("  tasks: {better} better, {same} about the same, {worse} worse".format(**h["tasks"]))
        out += [f"  {k}: {h['before'][k]:.1f} -> {h['after'][k]:.1f}" for k in h["after"]]
        out += ["  by eval (clues only, too few tasks for a verdict)"] * bool(x["evals"]) + [line(e, c) for e, c in x["evals"].items()]
    return "\n".join(out)


def cmd_compare(args) -> int:
    r = report(Path(args.results), args.before, args.after)
    (Path(args.results) / "verdict.json").write_text(json.dumps(r, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps(r, indent=1) if args.json else render(r))
    return EXIT[r["verdict"]]


def cmd_power(args) -> int:
    rows = []
    if args.results:
        r = report(Path(args.results), args.before, args.after)
        rows = [(n, x["total"]["sd"], x["total"]["n"]) for n, x in {**r["languages"], "all languages": r["all"]}.items()]
    else:
        rows = [(s.name, args.sd, len(s.tasks())) for s in scoring.suites()]
        rows.append(("all languages", args.sd, sum(r[2] for r in rows)))
    for name, sd, n in rows:
        print(f"{name}: {n} tasks, differences spread by {sd:.1f} points -> can show a change of {stats.detectable(sd, n):.1f} "
              f"points or more; a 5-point change needs {stats.tasks_needed(sd, 5)} tasks")
    return 0


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    c = sub.add_parser("check")
    c.add_argument("--suite", action="append")
    c.add_argument("--task", action="append", type=lambda x: x or "(empty)")
    c.add_argument("--freeze", action="store_true", help="record the reference solution's test counts")
    c.add_argument("--min-per-eval", type=int, default=6)
    c.add_argument("-v", "--verbose", action="store_true")
    c = sub.add_parser("prepare")
    c.add_argument("results")
    c.add_argument("--arm", action="append", required=True)
    c.add_argument("--runs", type=int, default=3)
    c.add_argument("--suite", action="append")
    c.add_argument("--task", action="append")
    c = sub.add_parser("score")
    c.add_argument("results")
    for name in ("compare", "power"):
        c = sub.add_parser(name)
        c.add_argument("results", nargs="?" if name == "power" else None)
        c.add_argument("--before", default="without")
        c.add_argument("--after", default="with")
        if name == "compare":
            c.add_argument("--json", action="store_true")
        else:
            c.add_argument("--sd", type=float, default=15.0, help="assumed spread, until a real run gives one")
    args = ap.parse_args(argv)
    try:
        return {"check": cmd_check, "prepare": cmd_prepare, "score": cmd_score, "compare": cmd_compare, "power": cmd_power}[args.cmd](args)
    except scoring.EvalError as e:
        print(f"error: {e}", file=sys.stderr)
        return 3


if __name__ == "__main__":
    sys.exit(main())
