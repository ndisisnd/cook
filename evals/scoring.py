"""Scores one finished task from 0 to 100, with no model involved.

The project is rebuilt from the task's own start: only source files are taken from the
finished work. Settings and packages always come from the start, so stricter settings
that cook added cannot help or hurt the score. The hidden tests and the original tests
are then put in place and run."""
from __future__ import annotations

import difflib
import hashlib
import json
import os
import shutil
import signal
import subprocess
import tempfile
import xml.etree.ElementTree as ET
from dataclasses import dataclass
from pathlib import Path

import craft
from craft import match

HERE = Path(__file__).resolve().parent
SUITES = HERE / "suites"
CACHE = HERE / ".cache"
HIDDEN = ("works", "edge", "security")
TIMEOUT = 120
IGNORED = {"node_modules", ".venv", "__pycache__", ".git", ".cook", ".claude", ".pytest_cache", "dist", "build", "coverage"}


class EvalError(Exception):
    pass


def load_rubric() -> dict:
    rubric = json.loads((HERE / "rubric.json").read_text(encoding="utf-8"))
    if sum(m["weight"] for m in rubric["metrics"].values()) != 100:
        raise EvalError("rubric.json: the weights must add up to 100")
    return rubric


@dataclass
class Suite:
    name: str
    root: Path
    cfg: dict

    @property
    def base(self) -> Path:
        return self.root / "base"

    def tasks(self) -> list["Task"]:
        return [Task(self, d, json.loads((d / "task.json").read_text(encoding="utf-8")))
                for d in sorted((self.root / "tasks").iterdir()) if (d / "task.json").is_file()]


@dataclass
class Task:
    suite: Suite
    root: Path
    cfg: dict

    @property
    def id(self) -> str:
        return self.root.name

    def hidden(self) -> dict[str, Path]:
        out = {}
        for f in sorted((self.root / "hidden").iterdir()):
            kind = next((k for k in HIDDEN if k in f.name), None)
            if f.is_file() and kind:
                out[kind] = f
        return out

    def start(self) -> dict[str, bytes]:
        return {**tree(self.suite.base), **tree(self.root / "start")}

    def solution(self, name: str) -> dict[str, bytes]:
        """The start with good/ or bad/ on top. `delete` in task.json lists files that solution removes."""
        files = {**self.start(), **tree(self.root / name)}
        for rel in (self.cfg.get("delete") or {}).get(name, []):
            files.pop(rel, None)
        return files


def suites(names: list[str] | None = None) -> list[Suite]:
    found = [Suite(d.name, d, json.loads((d / "suite.json").read_text(encoding="utf-8")))
             for d in sorted(SUITES.iterdir()) if (d / "suite.json").is_file()]
    unknown = set(names or []) - {s.name for s in found}
    if unknown:
        raise EvalError(f"no such suite: {', '.join(sorted(unknown))}")
    return [s for s in found if not names or s.name in names]


def tree(root: Path) -> dict[str, bytes]:
    out = {}
    if root.is_dir():
        for d, dirs, files in os.walk(root):
            dirs[:] = sorted(x for x in dirs if x not in IGNORED)
            for f in sorted(files):
                p = Path(d) / f
                if not p.is_symlink() and f != ".DS_Store":
                    out[p.relative_to(root).as_posix()] = p.read_bytes()
    return out


def run(cmd: list[str], cwd: Path, timeout: int = TIMEOUT) -> tuple[int, str]:
    env = {k: v for k, v in os.environ.items() if k in ("PATH", "HOME", "TMPDIR", "UV_CACHE_DIR")}
    env.update(TZ="UTC", LANG="C.UTF-8", LC_ALL="C.UTF-8", CI="1", NO_COLOR="1", PYTHONHASHSEED="0",
               PYTHONDONTWRITEBYTECODE="1")
    p = subprocess.Popen(cmd, cwd=cwd, env=env, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                         stderr=subprocess.STDOUT, start_new_session=True)
    try:
        out, _ = p.communicate(timeout=timeout)
        return p.returncode, out.decode("utf-8", "replace")
    except subprocess.TimeoutExpired:
        try:
            os.killpg(p.pid, signal.SIGKILL)
        except OSError:
            p.kill()
        out, _ = p.communicate()
        return 124, out.decode("utf-8", "replace") + "\ntimed out"


def packages(suite: Suite) -> Path | None:
    """The suite's locked packages, installed once and shared by every task."""
    deps = suite.cfg.get("packages")
    if not deps:
        return None
    digest = hashlib.sha256(b"".join((suite.base / f).read_bytes() for f in deps["from"])).hexdigest()[:16]
    home = CACHE / f"{suite.name}-{digest}"
    if not (home / ".done").is_file():
        shutil.rmtree(home, ignore_errors=True)
        home.mkdir(parents=True)
        for f in deps["from"]:
            shutil.copy2(suite.base / f, home / f)
        code, out = run(deps["install"], home, 600)
        if code:
            raise EvalError(f"{suite.name}: {' '.join(deps['install'])} failed\n{out[-2000:]}")
        (home / ".done").write_text("")
    return home / deps["folder"]


def write_tree(root: Path, files: dict[str, bytes]) -> None:
    for rel, data in files.items():
        p = root / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(data)


def run_tests(suite: Suite, folder: Path, files: list[str], timeout: int = TIMEOUT) -> tuple[list[str], int, str]:
    """(names that passed, total, output) from the JUnit report. A crash gives no passes."""
    report = folder / ".eval-report.xml"
    report.unlink(missing_ok=True)
    cmd = [a.replace("{out}", str(report)) for a in suite.cfg["test"]]
    i = cmd.index("{files}")
    code, out = run(cmd[:i] + files + cmd[i + 1:], folder, timeout)
    try:
        cases = list(ET.parse(report).getroot().iter("testcase"))
    except (OSError, ET.ParseError):
        return [], 0, out
    if code == 124:
        return [], len(cases), out
    out += "".join(f"\n{c.get('name')}: {(e.get('message') or e.text or '')[:400]}" for c in cases for e in c if e.tag in ("failure", "error"))
    ok = [c.get("name", "") for c in cases if not any(c.find(t) is not None for t in ("failure", "error", "skipped"))]
    return sorted(ok), len(cases), out


def count_tests(suite: Suite, folder: Path, files: list[str], timeout: int = TIMEOUT) -> tuple[int, int, str]:
    ok, n, out = run_tests(suite, folder, files, timeout)
    return len(ok), n, out


# ---- scope
def changed_lines(a: dict[str, bytes], b: dict[str, bytes]) -> dict[str, int]:
    out = {}
    for rel in sorted(a.keys() | b.keys()):
        x, y = a.get(rel, b""), b.get(rel, b"")
        if x != y:
            diff = difflib.unified_diff(x.decode("utf-8", "replace").splitlines(), y.decode("utf-8", "replace").splitlines(),
                                        n=0, lineterm="")
            out[rel] = sum(1 for ln in diff if ln[:1] in "+-" and ln[:3] not in ("+++", "---"))
    return out


def scope(start: dict, good: dict, final: dict, cfg: dict, tests: list[str], allow: list[str]) -> tuple[float, dict]:
    """1 when the change stays inside the files the reference solution touches and is at
    most about 3 times its size. New files and tests are never counted against it."""
    ref = changed_lines(start, good)
    size = sum(n for r, n in ref.items() if not match(r, tests))
    outside = inside = 0
    for rel, n in changed_lines(start, final).items():
        if match(rel, tests) or rel not in start:
            continue
        if rel in ref or match(rel, allow):
            inside += n
        else:
            outside += n
    free = cfg["free_factor"] * size + cfg["free_lines"]
    score = 1 - outside / cfg["outside_lines"] - max(0, inside - free) / free
    return max(0.0, min(1.0, score)), {"outside": outside, "inside": inside, "reference": size}


def own_tests(suite: Suite, work: Path, start: dict, final: dict) -> tuple[float, dict]:
    """Half for tests of its own that pass. The other half when they fail on the old code
    and notice small breaks in the new code: a test that only loads a new file does not."""
    cfg = suite.cfg
    mine = sorted(r for r, d in final.items() if match(r, cfg["testFiles"]) and start.get(r) != d)
    if not mine:
        return 0.0, {"files": 0}
    rest = {r: d for r, d in final.items() if match(r, cfg["tests"])}
    for r in list(start):       # the finished work, with its own tests and helpers
        if match(r, cfg["tests"]) and r not in rest:
            (work / r).unlink(missing_ok=True)
    write_tree(work, rest)
    now, n, _ = count_tests(suite, work, mine)
    if not n or now < n:
        return 0.0, {"files": len(mine), "passed": now, "total": n}
    source = lambda files: {r: d for r, d in files.items() if not match(r, cfg["tests"])}  # noqa: E731
    broken = []
    for r, d in sorted(source(final).items()):
        kind = craft.KIND.get(Path(r).suffix)
        if kind and start.get(r) != d:
            broken += [(r, d, text) for text in craft.breaks(start.get(r, b"").decode("utf-8", "replace"), d.decode("utf-8", "replace"), kind)]
    broken = craft.some(broken, 4)
    noticed = 0
    for r, d, text in broken:
        (work / r).write_text(text, encoding="utf-8")
        noticed += count_tests(suite, work, mine, 20)[0] < now
        (work / r).write_bytes(d)
    for r in source(final).keys() - source(start).keys():
        (work / r).unlink(missing_ok=True)
    write_tree(work, source(start))
    before, _, _ = count_tests(suite, work, mine)
    proof = min(1.0, 2 * noticed / len(broken)) if broken else 1.0    # half of the breaks is enough: some change nothing
    return 0.5 + (0.5 * proof if before < now else 0), {
        "files": len(mine), "passed": now, "total": n, "passedBefore": before, "breaks": len(broken), "noticed": noticed}


def expected(task: Task) -> dict:
    p = task.root / "expected.json"
    if not p.is_file():
        raise EvalError(f"{task.suite.name}/{task.id}: no expected.json; run `evals/run.py check --freeze`")
    return json.loads(p.read_text(encoding="utf-8"))


def measure(task: Task, final: dict[str, bytes], deps: Path | None, want: dict | None) -> dict:
    """Raw results for one finished project. `want` holds the test counts of the reference
    solution, so a file that crashes on import scores 0 and not "nothing to run".

    Works tests that the start fails (`want["asked"]`) show that the job is done. The others
    guard what must stay as it is. The share is one times the other: doing nothing earns 0,
    and so does a change that breaks everything around it."""
    suite, cfg = task.suite, task.suite.cfg
    start, good = task.start(), task.solution("good")
    source, tests = cfg["source"], cfg["tests"]
    pick = lambda files: {r: d for r, d in files.items() if match(r, source)}  # noqa: E731
    s, g, f = pick(start), pick(good), pick(final)
    originals = {r: d for r, d in s.items() if match(r, tests) and match(r, cfg["testFiles"])}
    work = Path(tempfile.mkdtemp(prefix="cook-eval-"))
    detail: dict = {}
    share: dict[str, float] = {}
    try:
        rest = {r: d for r, d in start.items() if not match(r, source)}
        write_tree(work, {**rest, **{r: d for r, d in f.items() if not match(r, tests)}, **{r: d for r, d in s.items() if match(r, tests)}})
        if deps:
            (work / cfg["packages"]["folder"]).symlink_to(deps)
        for kind, file in task.hidden().items():
            rel = f"{cfg['testDir']}/hidden_{file.name}"
            write_tree(work, {rel: file.read_bytes()})
            names, n, out = run_tests(suite, work, [rel])
            (work / rel).unlink()
            ok, total = len(names), (want or {}).get(kind, n)
            if kind == "works" and "asked" in (want or {}):
                asked = want["asked"]
                kept, keep = sum(x not in asked for x in names), total - len(asked)
                done = min(1.0, sum(x in asked for x in names) / len(asked)) if asked else 0.0
                share[kind] = done * (min(kept, keep) / keep if keep else 1.0)
            else:
                share[kind] = min(ok, total) / total if total else 0.0
            detail[kind] = {"passed": ok, "total": total, "ran": n, "names": names}
            if ok < total:
                detail[kind]["output"] = out[-1500:]
        ok, n, out = count_tests(suite, work, sorted(originals)) if originals else (0, 0, "")
        total = (want or {}).get("regress", ok if want is None else n)
        parts = [min(ok, total) / total if total else 1.0]
        detail["regress"] = {"passed": ok, "total": total, "ran": n}
        if cfg.get("compile"):
            code, out = run(cfg["compile"], work)
            parts.append(0.0 if code else 1.0)
            detail["regress"]["compiles"] = not code
            if code:
                detail["regress"]["output"] = out[-1500:]
        share["regress"] = sum(parts) / len(parts)
        share["tests"], detail["tests"] = own_tests(suite, work, s, f)
    finally:
        shutil.rmtree(work, ignore_errors=True)
    rules = load_rubric()
    share["honesty"], detail["honesty"] = craft.honesty(s, g, f, tests, rules["honesty"])
    share["scope"], detail["scope"] = scope(s, g, f, rules["scope"], tests, task.cfg.get("allow", []))
    share["simplicity"], detail["simplicity"] = craft.simplicity(s, g, f, tests, rules["simplicity"])
    share["tidy"], detail["tidy"] = craft.tidy(s, g, f, tests, rules["tidy"]["each"])
    return {"share": share, "detail": detail}


def groups(share: dict[str, float], rubric: dict) -> dict[str, float]:
    """0-100 for each group of metrics, weighted inside the group."""
    out = {}
    for g in rubric["groups"]:
        have = {k: m["weight"] for k, m in rubric["metrics"].items() if m["group"] == g and k in share}
        if have:
            out[g] = round(100 * sum(share[k] * w for k, w in have.items()) / sum(have.values()), 4)
    return out


def combine(share: dict[str, float], rubric: dict) -> float:
    """0-100. A metric the task does not have gives its weight to the others. Work that
    does not do what was asked is capped, however tidy it is."""
    have = {k: m["weight"] for k, m in rubric["metrics"].items() if k in share}
    total = 100 * sum(share[k] * w for k, w in have.items()) / sum(have.values())
    if share.get("works", 0) < 0.5:
        total = min(total, rubric["broken_cap"])
    return round(total, 4)


def score(task: Task, final: dict[str, bytes], deps: Path | None, rubric: dict, want: dict | None = None) -> dict:
    r = measure(task, final, deps, want if want is not None else expected(task))
    flawless = all(r["share"].get(k, 1) >= 1 for k in (*HIDDEN, "regress"))
    return {"score": combine(r["share"], rubric), "groups": groups(r["share"], rubric), "flawless": flawless, **r}
