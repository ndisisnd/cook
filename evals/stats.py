"""Statistics and the PASS / WARNING / FAIL verdict. Same input, same answer: every
random step uses a fixed seed. The unit is the task: runs of one task are averaged first,
because three runs of one task are not three independent tasks."""
from __future__ import annotations

import math
import random
from statistics import fmean, stdev

RANK = {"PASS": 0, "WARNING": 1, "FAIL": 2}


def sign_flip_p(diffs: list[float], resamples: int, seed: int) -> float:
    """Two-sided paired permutation test: if cook made no difference, each task's
    difference could as well have had the other sign."""
    moved = [d for d in diffs if abs(d) > 1e-12]
    if not moved:
        return 1.0
    seen, tol = abs(sum(moved)), 1e-9
    if len(moved) <= 13:   # few enough to try every combination
        n = 1 << len(moved)
        hits = sum(abs(sum(d if m >> i & 1 else -d for i, d in enumerate(moved))) >= seen - tol for m in range(n))
        return hits / n
    # Every sign pattern of 8 tasks is added up once, then looked up: the same test, faster.
    tables = []
    for i in range(0, len(moved), 8):
        part = moved[i:i + 8]
        tables.append([sum(d if m >> j & 1 else -d for j, d in enumerate(part)) for m in range(256)])
    rng, k = random.Random(seed), len(tables)
    hits = sum(abs(sum(t[b] for t, b in zip(tables, rng.randbytes(k)))) >= seen - tol for _ in range(resamples))
    return (hits + 1) / (resamples + 1)


def bootstrap_ci(diffs: list[float], resamples: int, seed: int) -> tuple[float, float]:
    """95% range for the average difference, by resampling tasks."""
    if not diffs:
        return (0.0, 0.0)
    rng, n = random.Random(seed), len(diffs)
    means = sorted(sum(rng.choices(diffs, k=n)) / n for _ in range(resamples))
    return means[int(0.025 * resamples)], means[min(resamples - 1, int(0.975 * resamples))]


def compare(before: dict[str, float], after: dict[str, float], cfg: dict) -> dict:
    """before/after: {task: average score}. Only tasks present in both are compared."""
    tasks = sorted(before.keys() & after.keys())
    diffs = [after[t] - before[t] for t in tasks]
    if not tasks:
        return {"n": 0, "before": 0.0, "after": 0.0, "diff": 0.0, "p": 1.0, "ci": [0.0, 0.0], "sd": 0.0}
    lo, hi = bootstrap_ci(diffs, cfg["resamples"], cfg["seed"])
    return {"n": len(tasks), "before": fmean(before[t] for t in tasks), "after": fmean(after[t] for t in tasks),
            "diff": fmean(diffs), "p": sign_flip_p(diffs, cfg["resamples"], cfg["seed"]), "ci": [lo, hi],
            "sd": stdev(diffs) if len(diffs) > 1 else 0.0}


def judge(total: dict, metrics: dict[str, dict], rubric: dict, verdicts: int = 1,
          problems: list[str] | None = None) -> tuple[str, list[str]]:
    """The verdict for one language, or for all tasks together.

    FAIL     the combined score is clearly lower, or a guarded metric is.
    PASS     the combined score is clearly higher by at least min_gain, no guarded metric
             shows a drop, and enough complete data stands behind it.
    WARNING  everything else, "no clear difference" included. A guarded metric warns at a
             marked drop even when luck could explain it; the others only when it cannot.

    `verdicts` is how many are given at once. A FAIL divides alpha by it, so that asking
    four times does not make a false alarm four times as likely."""
    v = rubric["verdict"]
    fail, warn = [], list(problems or [])
    if total["n"] < v["min_tasks"]:
        warn.append(f"only {total['n']} tasks compared; the verdict needs {v['min_tasks']}")
    if total["diff"] < 0 and total["p"] < v["alpha"]:
        text = f"combined score dropped {-total['diff']:.1f} points (p={total['p']:.4f})"
        (fail if total["p"] < v["alpha"] / verdicts else warn).append(text)
    for name, m in metrics.items():
        if m["diff"] >= 0 or not m["n"]:
            continue
        text = f"{name} dropped {-m['diff']:.1f} points (p={m['p']:.4f})"
        if rubric["metrics"][name]["guard"] and m["p"] < v["guard_fail_alpha"] / verdicts:
            fail.append(text)
        elif m["p"] < v["alpha"] or (rubric["metrics"][name]["guard"] and m["diff"] <= -v["warn_drop"]):
            warn.append(text)
    if fail:
        return "FAIL", fail + warn
    if total["diff"] <= 0 or total["p"] >= v["alpha"]:
        warn.append(f"no clear gain: {total['diff']:+.1f} points (p={total['p']:.4f})" if total["diff"] >= 0
                    or total["p"] >= v["alpha"] else "no gain")
    elif total["diff"] < v["min_gain"]:
        warn.append(f"the gain is real but tiny: {total['diff']:+.1f} points")
    return ("WARNING", warn) if warn else ("PASS", [f"combined score rose {total['diff']:.1f} points (p={total['p']:.4f})"])


def overall(everything: str, languages: dict[str, dict], rubric: dict) -> tuple[str, list[str]]:
    """The headline. All tasks together carry the proof, because one language alone has
    too few to show a normal-sized gain. Any language can still veto it."""
    v = rubric["verdict"]
    failed = [n for n, x in languages.items() if x["verdict"] == "FAIL"]
    if failed:
        return "FAIL", [f"{n} fails on its own" for n in failed]
    lower = [n for n, x in languages.items() if x["total"]["diff"] < 0 and x["total"]["p"] < v["alpha"]]
    notes = [f"{n} looks worse on its own" for n in lower]
    # One language has 6 security tasks: too few to ever reach the FAIL limit, so gains
    # elsewhere must not hide a collapse there.
    notes += [f"{n}: {m} dropped {-c['diff']:.0f} points" for n, x in languages.items() for m, c in x["metrics"].items()
              if rubric["metrics"][m]["guard"] and c["diff"] <= -2 * v["warn_drop"] and c["p"] < v["alpha"]]
    if notes and everything == "PASS":
        return "WARNING", notes
    unproven = [n for n, x in languages.items() if x["verdict"] != "PASS"]
    return everything, [f"not proven on its own: {', '.join(unproven)}"] if unproven else []


# 80% chance of seeing the effect, at 5% two-sided.
POWER_Z = 1.959964 + 0.841621


def detectable(sd: float, n: int) -> float:
    return POWER_Z * sd / math.sqrt(n) if n else float("inf")


def tasks_needed(sd: float, effect: float) -> int:
    return math.ceil((POWER_Z * sd / effect) ** 2)
