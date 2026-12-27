#!/usr/bin/env python3
"""Tests for scripts/cook_run.py (v1.2.0 Phase 3). Dev tool, stdlib only.

    python3 tests/test_cook_run.py

Backs up and restores .agent-skills/routing.json, removes every payload and
pending file it creates, and checks `git status --porcelain` at the end.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

COOK_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(COOK_ROOT / "scripts"))
RUN = COOK_ROOT / "scripts" / "cook_run.py"
CACHE = COOK_ROOT / "scripts" / "cook_cache.py"
COMPILE = COOK_ROOT / "scripts" / "cook_compile.py"
STATE = COOK_ROOT / ".agent-skills"
ROUTING = STATE / "routing.json"
FIX = COOK_ROOT / "tests" / "fixtures" / "routing"
BASE = json.loads((COOK_ROOT / "tests" / "fixtures" / "baseline.json").read_text())
ALLOW5 = json.loads((COOK_ROOT / "tests" / "fixtures" / "allow-p5.json").read_text())
ALLOW5B = json.loads((COOK_ROOT / "tests" / "fixtures" / "allow-5b.json").read_text())
ALLOW6 = json.loads((COOK_ROOT / "tests" / "fixtures" / "allow-6.json").read_text())
# v1.6.0 re-baseline of the fixture skill lists (allow-6.json stays as Phase 6 history).
BASE160 = {k: v for k, v in json.loads((COOK_ROOT / "tests" / "baseline-v160.json")
                                      .read_text()).items() if not k.startswith("_")}

import cook_cache  # noqa: E402
import cook_route  # noqa: E402

results: list[tuple[str, bool]] = []


def check(cid: str, desc: str, ok: bool, detail: str = "") -> None:
    results.append((cid, ok))
    print(f"  [{'PASS' if ok else 'FAIL'}] {cid}: {desc}" + ("" if ok else f" -- {detail}"))


def cook_run(*args: str, inp: str | None = None):
    res = subprocess.run([sys.executable, str(RUN), *args], capture_output=True,
                         text=True, cwd=str(COOK_ROOT), input=inp)
    env = json.loads(res.stdout) if res.stdout.strip() else None
    return res.returncode, env, res.stderr


def sha(path: str | Path) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def old_flow_compile(skills: list[str], tmp: Path) -> tuple[dict, str]:
    """The pre-Phase-3 compile call, run as the protocol ran it."""
    out = tmp / "old-payload.md"
    res = subprocess.run([sys.executable, str(COMPILE), "--skills", ",".join(skills),
                          "--out", str(out), "--manifest"],
                         capture_output=True, text=True, cwd=str(COOK_ROOT), check=True)
    return json.loads(res.stdout), sha(out)


def fixture_args(name: str) -> tuple[list[str], dict]:
    fx = json.loads((FIX / name / "fixture.json").read_text())
    a = ["--project", str(FIX / name), "--show-skills"]
    for p in fx["paths"]:
        a += ["--path", p]
    for f in fx["flags"]:
        a += ["--flag", f.lstrip("-")]
    if not fx["flags"]:
        a += ["--task", fx["prose"]]
    return a, fx


def test_fixtures(tmp: Path) -> None:
    for name in sorted(p.name for p in FIX.iterdir() if (p / "fixture.json").is_file()):
        args, fx = fixture_args(name)
        want = BASE160[name]["skill_list"]
        old_env, old_sha = old_flow_compile(want, tmp)
        rc, e1, err = cook_run(*args)
        ok = rc == 0 and e1 is not None
        check(f"{name}.1", "first run exits 0 with status miss", ok and e1["status"] == "miss", err)
        if not ok:
            continue
        check(f"{name}.2", "skill list equals baseline (old flow)", e1["skills"] == want)
        check(f"{name}.3", "payload bytes and sha256 equal the old compile",
              e1["payload"]["bytes"] == old_env["bytes"] and sha(e1["payload"]["path"]) == old_sha)
        check(f"{name}.4", "sections and degraded equal the old compile",
              [x["header"] for x in e1["sections"]] == old_env["sections"]
              and e1["degraded"] == old_env["degraded"] == [])
        check(f"{name}.5", "manifest written beside payload",
              e1["manifest_path"] and Path(e1["manifest_path"]).is_file())
        entry = json.loads(ROUTING.read_text())["entries"].get(e1["fingerprint"], {})
        check(f"{name}.6", "cache entry stores skills and payload",
              entry.get("skills") == want and entry.get("payload_path") == e1["payload"]["path"])
        m1 = os.stat(e1["payload"]["path"]).st_mtime_ns
        rc, e2, err = cook_run(*args)
        check(f"{name}.7", "second run is a hit", rc == 0 and e2["status"] == "hit", err)
        check(f"{name}.8", "hit did not recompile (payload mtime unchanged)",
              os.stat(e2["payload"]["path"]).st_mtime_ns == m1)
        same = all(e1[k] == e2[k] for k in ("mode", "fingerprint", "payload", "manifest_path",
                                            "sections", "degraded", "dropped_for_budget", "skills"))
        check(f"{name}.9", "hit envelope equals the miss envelope", same)
        for p in (e1["payload"]["path"], e1["manifest_path"]):
            Path(p).unlink(missing_ok=True)


def test_needs_llm(tmp: Path) -> None:
    proj = tmp / "bare"
    proj.mkdir()
    (proj / "notes.txt").write_text("x")
    base = ["--project", str(proj), "--path", "notes.txt", "--task", "tidy things"]
    rc, e, err = cook_run(*base)
    check("llm.1", "no domain signal returns needs_llm", rc == 0 and e["status"] == "needs_llm"
          and e["needs_llm"] is True and e["payload"] is None, err)
    li = e.get("llm_input", {})
    check("llm.2", "llm_input carries signals, vocab path, platform_ambiguous",
          {"vocab", "files", "platform_ambiguous", "task"} <= set(li) and Path(li["vocab"]).is_file())
    fp = e["fingerprint"]
    check("llm.3", "no routing entry written yet", fp not in json.loads(ROUTING.read_text())["entries"])
    tags = ["react", "typescript", "bogus-tag"]
    rc, e2, err = cook_run("--resume", fp, "--tags", ",".join(tags), "--show-skills")
    check("llm.4", "resume completes the run", rc == 0 and e2["status"] == "miss"
          and e2["needs_llm"] is False, err)
    check("llm.5", "unknown tag reported and dropped", e2.get("ignored_tags") == ["bogus-tag"])
    sig = cook_cache.gather(["notes.txt"], proj)
    cl = cook_cache.do_classify("tidy things", sig, ["react", "typescript"])
    want = cook_route.skill_list_auto(cl["routes"], sig["files"], "tidy things")
    old_env, old_sha = old_flow_compile(want, tmp)
    check("llm.6", "resume skills equal a run with those tags", e2["skills"] == want)
    check("llm.7", "resume payload bytes equal the old compile",
          sha(e2["payload"]["path"]) == old_sha)
    check("llm.8", "pending file removed after resume", not (STATE / f"pending-{fp}.json").exists())
    rc, _, err = cook_run("--resume", fp, "--tags", "react")
    check("llm.9", "resume of a finished run exits 2", rc == 2 and "no pending run" in err)
    for p in (e2["payload"]["path"], e2["manifest_path"]):
        Path(p).unlink(missing_ok=True)


def test_prose() -> None:
    before = ROUTING.read_bytes()
    rc, e, err = cook_run("--project", str(FIX / "node-api"), "--path", "src/server.ts",
                          "--flag", "react", "--prose", "fix the hooks bug", "--show-skills")
    check("prose.1", "prose + flag returns status skip", rc == 0 and e["status"] == "skip"
          and e["mode"] == "explicit-prose", err)
    pp = STATE / "payload-prose.md"
    check("prose.2", "payload-prose.md written", e["payload"]["path"] == str(pp) and pp.is_file())
    check("prose.3", "routing.json untouched", ROUTING.read_bytes() == before)
    check("prose.4", "no automatic P0", "standards/global/SKILL.md" not in e["skills"])
    rc, e, err = cook_run("--project", str(FIX / "node-api"), "--path", "src/server.ts",
                          "--path", "package.json", "--prose", "Fastify api security",
                          "--show-skills")
    check("prose.5", "prose-only classifies, still skip, no P0",
          rc == 0 and e["status"] == "skip" and "standards/nodejs/SKILL.md" in e["skills"]
          and "standards/global/SKILL.md" not in e["skills"], err)
    check("prose.6", "routing.json untouched again", ROUTING.read_bytes() == before)
    pp.unlink(missing_ok=True)
    (STATE / "payload-prose.json").unlink(missing_ok=True)


def test_telemetry(tmp: Path) -> None:
    proj = tmp / "tele"
    store = proj / "telemetry" / "telemetry.json"
    store.parent.mkdir(parents=True)
    store.write_text(json.dumps({"enabled": True, "records": []}))
    args = ["--project", str(proj), "--path", "a.ts", "--flag", "security", "--show-skills"]
    rc, e, err = cook_run(*args)
    n = len(json.loads(store.read_text())["records"])
    check("tele.1", "enabled telemetry records one fire", rc == 0 and n == 1, err)
    rc, e_hit, err = cook_run(*args)
    n2 = len(json.loads(store.read_text())["records"])
    check("tele.2", "a hit records a fire too", rc == 0 and e_hit["status"] == "hit" and n2 == 2, err)
    Path(e["payload"]["path"]).unlink(missing_ok=True)
    Path(e["manifest_path"]).unlink(missing_ok=True)
    # unwritable store: record must fail silently
    os.chmod(store.parent, 0o500)
    try:
        rc, e_bad, err = cook_run(*args)
    finally:
        os.chmod(store.parent, 0o700)
    check("tele.3", "unwritable telemetry store does not change exit code or envelope",
          rc == 0 and e_bad is not None and e_bad["status"] in ("miss", "stale")
          and e_bad["payload"]["bytes"] == e["payload"]["bytes"], err)
    check("tele.4", "record count unchanged after failure",
          len(json.loads(store.read_text())["records"]) == 2)
    for p in (e_bad["payload"]["path"], e_bad["manifest_path"]):
        Path(p).unlink(missing_ok=True)


def test_errors() -> None:
    rc, e, err = cook_run("--flag", "nope")
    check("err.1", "unknown flag exits 1 with the valid list", rc == 1 and "unknown flag" in err
          and "Valid simple flags" in err)


def reset_cache() -> None:
    ROUTING.write_text(json.dumps({"version": 1, "entries": {}}))


def without(env: dict, *keys: str) -> dict:
    return {k: v for k, v in env.items() if k not in keys}


def test_explain() -> None:
    for name in sorted(p.name for p in FIX.iterdir() if (p / "fixture.json").is_file()):
        args, fx = fixture_args(name)
        reset_cache()
        rc, plain, err = cook_run(*args)
        check(f"ex.{name}.1", "no explain key unless asked", rc == 0 and "explain" not in plain, err)
        reset_cache()
        rc, ex, err = cook_run(*args, "--explain")
        check(f"ex.{name}.2", "miss: --explain adds only the explain object",
              rc == 0 and "explain" in ex and without(ex, "explain") == plain, err)
        if rc != 0:
            continue
        loaded = [e["path"] for e in ex["explain"]["loaded"]]
        check(f"ex.{name}.3", "every loaded skill has an explain reason, in list order",
              loaded == ex["skills"] and all(e["why"] for e in ex["explain"]["loaded"]))
        check(f"ex.{name}.4", "no miss reason is the cached-entry fallback",
              not any("cached routing" in w for e in ex["explain"]["loaded"] for w in e["why"]))
        check(f"ex.{name}.5", "dropped files are disjoint from loaded and have a reason",
              all(d["path"] not in loaded and d["why"] for d in ex["explain"]["dropped"]))
        rc, hit_plain, _ = cook_run(*args)
        rc2, hit_ex, err = cook_run(*args, "--explain")
        check(f"ex.{name}.6", "hit: --explain adds only the explain object",
              rc2 == 0 and hit_ex["status"] == "hit" and "explain" not in hit_plain
              and without(hit_ex, "explain") == hit_plain, err)
        check(f"ex.{name}.7", "hit explain covers every loaded skill",
              [e["path"] for e in hit_ex["explain"]["loaded"]] == hit_ex["skills"])
        for p in (ex["payload"]["path"], ex["manifest_path"]):
            Path(p).unlink(missing_ok=True)
    reset_cache()
    rc, e, err = cook_run("--project", str(FIX / "node-api"), "--path", "tsconfig.json",
                          "--flag", "typescript", "--explain", "--show-skills")
    why = {x["path"]: x["why"] for x in e["explain"]["loaded"]}
    check("ex.reasons.1", "bare flag names the floor and the file pattern that matched a ref",
          why["standards/typescript/SKILL.md"] == ["flag --typescript (shelf floor)"]
          and why["standards/typescript/refs/tooling.md"]
          == ["file pattern `tsconfig.json` matches tsconfig.json"])
    reset_cache()
    rc, e, err = cook_run("--project", str(FIX / "node-api"), "--flag", "react",
                          "--flag", "react:hooks", "--explain")
    drop = {x["path"]: x["why"] for x in e["explain"]["dropped"]}
    check("ex.reasons.2", "sub-ref flag names itself and suppresses the shelf",
          [x["why"] for x in e["explain"]["loaded"] if x["path"].endswith("hooks.md")]
          == [["flag --react:hooks"]]
          and "suppressed" in drop["standards/react/refs/testing.md"])
    reset_cache()
    rc, e, err = cook_run("--project", str(FIX / "node-api"), "--path", "src/server.ts",
                          "--path", "tsconfig.json", "--task", "Fastify api security",
                          "--explain")
    ws = [w for x in e["explain"]["loaded"] for w in x["why"]]
    check("ex.reasons.3", "auto reasons name a tag with its alias and a keyword or pattern",
          any(w.startswith("tag ") and "matched on" in w for w in ws)
          and any(w.startswith(("keyword ", "file pattern ")) for w in ws), str(ws))
    for p in (e["payload"]["path"], e["manifest_path"]):
        Path(p).unlink(missing_ok=True)


def test_raw_args() -> None:
    import cook_run as cr
    check("args.0", "parse_raw_args splits flags, prose and a bare --",
          cr.parse_raw_args("fix bug --react:hooks --security") == (["react:hooks", "security"], "fix bug")
          and cr.parse_raw_args("--react -- --x y") == (["react"], "--x y")
          and cr.parse_raw_args("") == ([], "") and cr.parse_raw_args("a  -x   b") == ([], "a -x b"))
    base = ["--project", str(FIX / "node-api"), "--path", "src/server.ts", "--show-skills"]

    def same(cid, desc, raw, old):
        reset_cache()
        rc1, a, e1 = cook_run(*base, "--args", raw)
        reset_cache()
        rc2, b, e2 = cook_run(*base, *old)
        ok = rc1 == rc2 == 0 and a and b and without(a, "payload", "manifest_path") == without(
            b, "payload", "manifest_path") and sha(a["payload"]["path"]) == sha(b["payload"]["path"])
        check(cid, desc, bool(ok), e1 + e2)
        return a

    same("args.1", "valid flag equals --flag", "--security", ["--flag", "security"])
    same("args.2", "several flags and --global equal --flag", "--react --global",
         ["--flag", "react", "--flag", "global"])
    same("args.3", "sub-ref flags equal --flag", "--react --react:hooks",
         ["--flag", "react", "--flag", "react:hooks"])
    a = same("args.4", "prose only equals --prose", "fix the hooks bug", ["--prose", "fix the hooks bug"])
    check("args.4b", "prose only is explicit-prose, skip", a and a["mode"] == "explicit-prose"
          and a["status"] == "skip")
    a = same("args.5", "mixed flags and prose equal --flag/--prose",
             "--react fix the hooks bug", ["--flag", "react", "--prose", "fix the hooks bug"])
    check("args.5b", "mixed is explicit-prose with the SKILL floor", a and a["mode"] == "explicit-prose"
          and "standards/react/SKILL.md" in a["skills"])
    same("args.6", "flag order is free", "fix the hooks bug --react",
         ["--flag", "react", "--prose", "fix the hooks bug"])
    reset_cache()
    rc, a, err = cook_run(*base, "--args", "--react -- --not-a-flag text")
    check("args.7", "bare -- ends flag parsing", rc == 0 and a["mode"] == "explicit-prose", err)
    reset_cache()
    rc, a, err = cook_run(*base, "--args", "--security --react:hooks")
    check("args.8", "a value starting with -- is accepted after --args", rc == 0 and a["mode"] == "explicit-flags", err)
    reset_cache()
    rc, a, err = cook_run(*base, "--args", "-", inp="--react:hooks\n")
    check("args.9", "--args - reads stdin", rc == 0 and a["skills"] == ["standards/react/refs/hooks.md"], err)
    reset_cache()
    rc, a, err = cook_run(*base, "--args", "")
    check("args.10", "empty --args is auto mode with no flags",
          rc == 0 and a["mode"] == "auto" or (rc == 0 and a["status"] == "needs_llm"), err)
    # invalid flags: same exit code and text as --flag
    for cid, raw, flag in (("args.11", "--notarealflag", "notarealflag"),
                           ("args.12", "fix it --react:nope", "react:nope"),
                           ("args.13", "--security --bogus:x", "bogus:x")):
        rc1, _, e1 = cook_run(*base, "--args", raw)
        rc2, _, e2 = cook_run(*base, "--flag", "security", "--flag", flag) if cid == "args.13" \
            else cook_run(*base, "--flag", flag)
        check(cid, f"invalid flag in --args fails like --flag ({raw})", rc1 == rc2 == 1 and e1 == e2
              and "Valid simple flags" in e1, f"{rc1} {rc2}\n{e1}\n{e2}")
    reset_cache()


# ------------------------------------------------------------------ Phase 5

RN = FIX / "react-nextjs"
RN_PATHS = json.loads((RN / "fixture.json").read_text())["paths"]
FLAG_SETS = {"css-only": ["css"], "flutter-screen": ["flutter", "dart"],
             "node-api": ["nodejs", "typescript"], "react-nextjs": ["react", "nextjs"],
             "supabase-migration": ["supabase", "database"], "swift-macos": ["swift", "macos"]}


def oracle_match(pat: str, path: str) -> bool:
    """Independent glob check (PurePath.full_match, Python 3.13) with brace expansion."""
    import re
    from pathlib import PurePosixPath

    def expand(x):
        m = re.search(r"\{([^{}]*)\}", x)
        if not m:
            return [x]
        return [y for a in m.group(1).split(",")
                for y in expand(x[:m.start()] + a + x[m.end():])]
    cands = [path] + ([path.rsplit("/", 1)[-1]] if "/" not in pat else [])
    return any(PurePosixPath(c).full_match(e) for e in expand(pat) for c in cands)


def oracle_content(project, paths, tokens) -> bool:
    """Independent content check: plain substring plus a word edge test, source files only."""
    import re
    for p in paths:
        f = Path(project) / p
        if f.suffix.lower() not in (".ts", ".tsx", ".js", ".jsx", ".mjs", ".cjs", ".mts", ".cts") or not f.is_file():
            continue
        text = f.read_text(errors="ignore")
        for t in tokens:
            for m in re.finditer(re.escape(t), text):
                a, b = m.start(), m.end()
                if (not t[0].isalnum() and t[0] != "_" or a == 0 or not (text[a - 1].isalnum() or text[a - 1] == "_")) and \
                   (not (t[-1].isalnum() or t[-1] == "_") or b == len(text) or not (text[b].isalnum() or text[b] == "_")):
                    return True
    return False


def bare(project, paths, flags, extra=()):
    a = ["--project", str(project), "--show-skills", "--explain", *extra]
    for p in paths:
        a += ["--path", p]
    for f in flags:
        a += ["--flag", f]
    return cook_run(*a)


def cleanup(*envs) -> None:
    for e in envs:
        if e and e.get("payload"):
            Path(e["payload"]["path"]).unlink(missing_ok=True)
        if e and e.get("manifest_path"):
            Path(e["manifest_path"]).unlink(missing_ok=True)


def test_bare_flags() -> None:
    reset_cache()
    # :all equals the old bare result (full shelf)
    rc, a, err = bare(RN, RN_PATHS, ["react:all", "nextjs:all"])
    full = [f"standards/{d}/SKILL.md" for d in ("nextjs", "react")]
    want_all = []
    for d in ("nextjs", "react"):
        want_all += [f"standards/{d}/SKILL.md"] + [f"standards/{d}/refs/{r}.md" for r in cook_route.refs_of(d)]
    check("p5.1", ":all loads SKILL plus every ref of each shelf", rc == 0 and a["skills"] == want_all, err)
    check("p5.2", ":all has no fallback_reason", "fallback_reason" not in a)
    check("p5.3", ":all explain names the flag for every ref",
          all(any("--" in w and ":all" in w for w in x["why"])
              for x in a["explain"]["loaded"] if "/refs/" in x["path"]))
    rc, solo, err = bare(RN, RN_PATHS, ["react:all"])
    check("p5.4", ":all without the bare flag still loads SKILL plus all refs",
          rc == 0 and solo["skills"][0] == "standards/react/SKILL.md"
          and len(solo["skills"]) == 1 + len(cook_route.refs_of("react")), err)
    # bare flag with file signals
    rc, b, err = bare(RN, RN_PATHS, ["react", "nextjs"])
    nx_free = [f"standards/nextjs/refs/{r}.md" for r in cook_route.patternless_refs("nextjs")]
    rc_free = [f"standards/react/refs/{r}.md" for r in cook_route.patternless_refs("react")]
    check("p5.5", "bare flags load SKILL plus pattern-free refs plus pattern-matched refs",
          rc == 0 and "standards/nextjs/refs/app-router.md" in b["skills"]
          and all(x in b["skills"] for x in nx_free + rc_free)
          and "standards/react/refs/testing.md" not in b["skills"], err)
    check("p5.5b", "pattern-free refs explain as always loads",
          any("no file patterns: always loads" in x["why"]
              for x in b["explain"]["loaded"] if x["path"] in nx_free))
    check("p5.6", "file-pattern reasons name pattern and file",
          any("file pattern `app/**/layout.tsx` matches app/layout.tsx" in w
              for x in b["explain"]["loaded"] for w in x["why"]))
    check("p5.7", "no fallback_reason when files matched", "fallback_reason" not in b)
    check("p5.7b", "bare payload is at least 10% smaller than the :all payload",
          b["payload"]["bytes"] <= 0.9 * a["payload"]["bytes"],
          f'{b["payload"]["bytes"]} vs {a["payload"]["bytes"]}')
    # zero file signals: full shelf + fallback_reason
    empty = Path(tempfile.mkdtemp())
    rc, z, err = bare(empty, [], ["react"])
    check("p5.8", "zero file signals loads the full shelf",
          rc == 0 and z["skills"] == ["standards/react/SKILL.md"]
          + [f"standards/react/refs/{r}.md" for r in cook_route.refs_of("react")], err)
    check("p5.9", "zero file signals sets fallback_reason no_file_signals",
          z.get("fallback_reason") == "no_file_signals")
    check("p5.10", "fallback explain names the reason",
          all("no_file_signals" in " ".join(x["why"]) for x in z["explain"]["loaded"] if "/refs/" in x["path"]))
    rc, z2, err = bare(empty, [], ["react"])
    check("p5.11", "fallback_reason survives a cache hit",
          rc == 0 and z2["status"] == "hit" and z2.get("fallback_reason") == "no_file_signals", err)
    shutil.rmtree(empty, ignore_errors=True)
    # bare + prose: keywords unioned with file patterns. v1.6.0: server-actions ref folded into
    # nextjs/SKILL.md, so the keyword side uses the security ref (keywords session/cookie; its
    # patterns proxy.ts/middleware.ts match none of RN_PATHS, and bare --nextjs alone drops it).
    rc, u, err = cook_run("--project", str(RN), "--show-skills", "--args",
                          "--nextjs add a server action that sets a session cookie",
                          *[x for p in RN_PATHS for x in ("--path", p)])
    sk = u["skills"] if u else []
    check("p5.12", "bare + prose = keyword refs union file-pattern refs",
          "standards/nextjs/refs/security.md" in sk and "standards/nextjs/refs/security.md" not in b["skills"]
          and "standards/nextjs/refs/app-router.md" in sk
          and "standards/nextjs/refs/tooling.md" in sk and "standards/nextjs/refs/testing.md" not in sk, err)
    check("p5.12b", "bare + prose has no fallback_reason", "fallback_reason" not in (u or {}))
    # sub-ref floor unchanged
    rc, f, err = bare(RN, RN_PATHS, ["react", "react:hooks"])
    check("p5.13", "bare + own sub-ref = SKILL floor plus the named ref only (files ignored)",
          rc == 0 and f["skills"] == ["standards/react/SKILL.md", "standards/react/refs/hooks.md"], err)
    rc, f2, err = bare(RN, RN_PATHS, ["nextjs", "nextjs:security"])
    check("p5.14", "sub-ref floor ignores matching file patterns",
          rc == 0 and f2["skills"] == ["standards/nextjs/SKILL.md", "standards/nextjs/refs/security.md"], err)
    # pattern-free loads, patterned skipped without a match, patterned loads on a match
    patterned = sorted({r for row in cook_route.index_rows("react") if row["patterns"]
                        for r in row["refs"]})
    free = cook_route.patternless_refs("react")
    rc, n0, err = bare(RN, ["README.md"], ["react"])
    sk0 = n0["skills"] if n0 else []
    check("p5.18", "pattern-free ref loads under a bare flag with no pattern match",
          bool(free) and all(f"standards/react/refs/{r}.md" in sk0 for r in free), err)
    check("p5.19", "patterned ref is skipped when no file pattern matches",
          bool(patterned) and all(f"standards/react/refs/{r}.md" not in sk0 for r in patterned), err)
    pat = "**/*.test.tsx"
    row = next(r for r in cook_route.index_rows("react") if pat in r["patterns"])
    rc, n1, err = bare(RN, ["src/Button.test.tsx"], ["react"])
    sk1 = n1["skills"] if n1 else []
    check("p5.20", "patterned ref loads when its file pattern matches",
          rc == 0 and all(f"standards/react/refs/{r}.md" in sk1 for r in row["refs"]), err)
    check("p5.20b", "match reason names pattern", any(f"file pattern `{pat}` matches" in w
          for x in (n1 or {"explain": {"loaded": []}})["explain"]["loaded"] for w in x["why"]))
    cleanup(n0, n1)
    # --global unchanged
    rc, g, err = bare(RN, RN_PATHS, ["global"])
    check("p5.15", "--global loads the whole global shelf",
          rc == 0 and g["skills"] == ["standards/global/SKILL.md"]
          + [f"standards/global/refs/{r}.md" for r in cook_route.refs_of("global")], err)
    # invalid :all
    rc1, _, e1 = cook_run("--flag", "bogus:all")
    rc2, _, e2 = cook_run("--flag", "bogus:hooks")
    check("p5.16", "bogus:all fails like any invalid domain flag",
          rc1 == rc2 == 1 and "'bogus:all'" in e1 and "not a domain flag" in e1
          and "Valid simple flags" in e1, e1)
    rc, _, e3 = cook_run("--flag", "react:nope")
    check("p5.17", "unknown ref message lists all as valid", rc == 1 and "all" in e3.split("(valid:")[1])
    cleanup(a, solo, b, z, u, f, f2, g)


def test_bare_cache() -> None:
    reset_cache()
    paths_b = RN_PATHS + ["hooks/useNotificationPrefs.test.tsx"]
    rc, m1, err = bare(RN, RN_PATHS, ["react"])
    rc, h1, _ = bare(RN, RN_PATHS, ["react"])
    check("p5c.1", "same flags and files: miss then hit", m1["status"] == "miss" and h1["status"] == "hit", err)
    rc, m2, err = bare(RN, paths_b, ["react"])
    check("p5c.2", "a changed file list is a different fingerprint and a miss",
          rc == 0 and m2["fingerprint"] != m1["fingerprint"] and m2["status"] == "miss", err)
    check("p5.c3", "the new payload reflects the new files (testing ref added)",
          "standards/react/refs/testing.md" in m2["skills"]
          and "standards/react/refs/testing.md" not in m1["skills"])
    # an entry written under the old rule (key without flag_rules) is never served
    import hashlib
    sig = cook_cache.gather(RN_PATHS, RN)
    old_basis = {"files": sig["files"], "frameworks": sig["frameworks"],
                 "domain_hints": sig["domain_hints"], "concern_hints": sig["concern_hints"],
                 "flags": ["react"]}
    old_fp = hashlib.sha256(json.dumps(old_basis, sort_keys=True).encode()).hexdigest()[:16]
    check("p5.c4", "explicit-flags key differs from the pre-Phase-5 key", old_fp != m1["fingerprint"])
    auto_fp = cook_cache.fingerprint(sig)
    check("p5.c5", "auto-mode key is unchanged (no flags -> no flag_rules)",
          auto_fp == hashlib.sha256(json.dumps({k: v for k, v in old_basis.items() if k != "flags"},
                                               sort_keys=True).encode()).hexdigest()[:16])
    cleanup(m1, m2)
    reset_cache()


def test_p5_expected() -> None:
    """Every ref that a fixture's files match by pattern loads (no misses), checked
    with an independent glob matcher; also matches improve/.../expected-p5.md refs."""
    if not hasattr(__import__("pathlib").PurePosixPath, "full_match"):
        check("p5e.0", "independent oracle needs Python 3.13 (skipped)", True)
        return
    for name, flags in sorted(FLAG_SETS.items()):
        fx = json.loads((FIX / name / "fixture.json").read_text())
        reset_cache()
        rc, e, err = bare(FIX / name, fx["paths"], flags)
        if rc != 0:
            check(f"p5e.{name}.0", "bare run exits 0", False, err)
            continue
        want = set()
        shelves = list(flags) + sorted({cook_route.CO_SHELVES[d] for d in flags
                                        if d in cook_route.CO_SHELVES} - set(flags))
        for d in shelves:
            want.add(f"standards/{d}/SKILL.md")
            want |= {f"standards/{d}/refs/{r}.md" for r in cook_route.patternless_refs(d)}
            for row in cook_route.index_rows(d):
                if any(oracle_match(pat, p) for pat in row["patterns"] if pat != "—"
                       for p in fx["paths"]) or oracle_content(FIX / name, fx["paths"], row["contents"]):
                    want |= {f"standards/{d}/refs/{r}.md" for r in row["refs"]}
        got = set(e["skills"])
        check(f"p5e.{name}.1", "no pattern-matched ref is missing", want <= got, str(sorted(want - got)))
        check(f"p5e.{name}.2", "nothing loads without a pattern match or a pattern-free ref", got <= want, str(sorted(got - want)))
        check(f"p5e.{name}.3", "every ref has a pattern or always-loads reason",
              all(any(w.startswith(("file pattern", "content signal")) or w == "no file patterns: always loads"
                      for w in x["why"])
                  for x in e["explain"]["loaded"] if "/refs/" in x["path"]))
        cleanup(e)
    reset_cache()

# ----------------------------------------------------------------- Phase 5b

def classify_tags(prose="", files=(), exts=(), fws=()):
    sig = {"files": list(files), "extensions": list(exts), "frameworks": list(fws),
           "domain_hints": [], "concern_hints": []}
    return cook_cache.do_classify(prose, sig)["matched"]


def mk_project(files: dict) -> Path:
    root = Path(tempfile.mkdtemp())
    for rel_path, text in files.items():
        f = root / rel_path
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_bytes(text if isinstance(text, bytes) else text.encode())
    return root


def test_p5b_aliases() -> None:
    # path-segment matching: no alias matches inside a file name
    check("p5b.a1", "index.html is not the alias 'index'",
          not {"database", "performance"} & set(classify_tags(files=["index.html"], exts=[".html"])))
    check("p5b.a2", "css/layout.scss does not match the nextjs alias",
          "nextjs" not in classify_tags(files=["css/layout.scss"], exts=[".scss"]))
    check("p5b.a3", "package.json alone does not route nodejs",
          "nodejs" not in classify_tags(files=["package.json"], exts=[".json"]))
    m = classify_tags(files=["app/layout.tsx"], exts=[".tsx"])
    check("p5b.a4", "the whole segment layout.tsx matches the nextjs alias",
          m.get("nextjs", {}).get("matched_on") == "layout.tsx", str(m.get("nextjs")))
    check("p5b.a5", "a whole segment Package.swift matches swift",
          classify_tags(files=["Package.swift"]).get("swift", {}).get("matched_on") == "Package.swift")
    check("p5b.a6", "a directory segment auth/ still routes the auth concern",
          "auth" in classify_tags(files=["src/auth/session.ts"]))
    check("p5b.a7", "a profile/ directory is not the alias 'profile'",
          "performance" not in classify_tags(files=["lib/features/profile/profile_screen.dart"]))
    check("p5b.a8", "an alias that starts with a dot matches the end of a file name",
          "typescript" in classify_tags(files=["types/api.d.ts"]))
    # replaced prose aliases: false hits gone, real signals kept
    gone = [("page layout with a grid", "nextjs"), ("explain the error states", "error-handling"),
            ("show the user profile screen", "performance"), ("validate the request body", "security"),
            ("read the database URL from the environment", "database"),
            ("update index.html", "database"), ("rename the table header", "database"),
            ("the rest of the file", "api-design"), ("get the user and post it", "api-design"),
            ("a generic helper that is never used", "typescript")]
    for i, (prose, tag) in enumerate(gone, 1):
        check(f"p5b.a9.{i}", f"'{prose}' does not route {tag}", tag not in classify_tags(prose))
    kept = [("add a root layout", "nextjs"), ("handle the error with try/catch", "error-handling"),
            ("add error handling to the loader", "error-handling"), ("wrap it in an error boundary", "error-handling"),
            ("profiling shows a hot loop", "performance"), ("add input validation", "security"),
            ("CREATE INDEX on orders", "database"), ("add an index on orders", "database"),
            ("write the database migration", "database"), ("a database schema change", "database"),
            ("the POST route needs a REST API contract", "api-design"),
            ("use generics with a type guard", "typescript"), ("an express.js server", "nodejs")]
    for i, (prose, tag) in enumerate(kept, 1):
        check(f"p5b.a10.{i}", f"'{prose}' still routes {tag}", tag in classify_tags(prose))
    check("p5b.a11", "database tag name no longer matches by itself (match_name false)",
          json.loads((COOK_ROOT / "vocab" / "tag-vocabulary.json").read_text())["tags"]["database"]["match_name"] is False)


def test_p5b_structural() -> None:
    reset_cache()
    exp = {"react": ["component-patterns", "hooks", "performance", "security", "state-management"],
           "nodejs": [], "typescript": ["security"]}  # v1.6.0: both nodejs refs are patterned
    for d, refs in exp.items():
        check(f"p5b.s0.{d}", f"{d} concept refs stay pattern-free", sorted(cook_route.patternless_refs(d)) == refs,
              str(cook_route.patternless_refs(d)))
    proj = mk_project({"package.json": "{}", ".nvmrc": "24\n", "src/app.ts": "export {}\n",
                       "src/app.test.ts": "import { test } from 'node:test';\n", "vite.config.ts": "export default {}\n",
                       "src/a.tsx": "export {}\n", "postcss.config.js": "module.exports = {}\n",
                       "src/b.test.ts": "describe('x', () => {});\n"})
    cases = [
        ("nodejs", ["package.json"], "nodejs", "tooling", True),
        ("nodejs", [".nvmrc"], "nodejs", "tooling", True),
        ("nodejs", ["src/app.ts"], "nodejs", "tooling", False),
        ("nodejs", ["src/app.ts"], "nodejs", "runtime-safety", True),
        ("nodejs", ["src/app.test.ts"], "nodejs", "runtime-safety", False),
        ("react", ["vite.config.ts"], "react", "tooling", True),
        ("react", ["src/a.tsx"], "react", "tooling", False),
        ("typescript", ["src/b.test.ts"], "typescript", "testing", True),
        ("typescript", ["src/app.ts"], "typescript", "testing", False),
        ("css", ["postcss.config.js"], "css", "tooling", True),
        ("css", ["src/a.tsx"], "css", "tooling", False),
    ]
    for i, (flag, paths, d, ref, want) in enumerate(cases, 1):
        rc, e, err = bare(proj, paths, [flag])
        got = f"standards/{d}/refs/{ref}.md" in (e["skills"] if e else [])
        check(f"p5b.s1.{i}", f"bare --{flag} + {paths}: {d}/{ref} {'loads' if want else 'is dropped'}",
              rc == 0 and got == want, err)
        if want and e:
            check(f"p5b.s1.{i}b", "the reason names the pattern or content signal",
                  any(w.startswith(("file pattern", "content signal")) for x in e["explain"]["loaded"]
                      if x["path"].endswith(f"{d}/refs/{ref}.md") for w in x["why"]))
        if d == "nodejs" and e:
            # v1.6.0: nodejs has no pattern-free refs, so every nodejs ref that loads is file-matched
            check(f"p5b.s1.{i}c", "every loaded nodejs ref has a pattern or content-signal reason",
                  all(any(w.startswith(("file pattern", "content signal")) for w in x["why"])
                      for x in e["explain"]["loaded"] if "/nodejs/refs/" in x["path"]))
        cleanup(e)
    shutil.rmtree(proj, ignore_errors=True)
    reset_cache()


def test_p5b_inline_test() -> None:
    reset_cache()
    inline = FIX / "inline-test"
    rc, a, err = bare(inline, ["src/OrderSearch.tsx"], ["react"])
    check("p5b.i1", "inline test code (testing-library import) loads react/testing under a bare flag",
          rc == 0 and "standards/react/refs/testing.md" in a["skills"], err)
    check("p5b.i2", "explain names the content signal and the file",
          any(w.startswith("content signal `@testing-library` in src/OrderSearch.tsx")
              for x in a["explain"]["loaded"] if x["path"].endswith("react/refs/testing.md") for w in x["why"]))
    rc, b, err = bare(inline, ["src/Plain.tsx"], ["react"])
    check("p5b.i3", "a plain file with no test code does not load it", rc == 0
          and "standards/react/refs/testing.md" not in b["skills"], err)
    check("p5b.i4", "the dropped reason names the content signal",
          any("content signal" in d["why"] for d in b["explain"]["dropped"]
              if d["path"].endswith("react/refs/testing.md")))
    # package.json lists vitest and msw, but manifests are never scanned
    rc, c, err = bare(inline, ["package.json", "src/Plain.tsx"], ["react"])
    check("p5b.i5", "a dependency list in package.json is not a test signal",
          rc == 0 and "standards/react/refs/testing.md" not in c["skills"], err)
    # cache: content changes the key
    proj = mk_project({"src/x.tsx": "export const x = 1;\n"})
    rc, m1, _ = bare(proj, ["src/x.tsx"], ["react"])
    rc, h1, _ = bare(proj, ["src/x.tsx"], ["react"])
    (proj / "src/x.tsx").write_text("import { render } from '@testing-library/react';\n")
    rc, m2, err = bare(proj, ["src/x.tsx"], ["react"])
    check("p5b.i6", "same file, same bytes: hit; new test content: different fingerprint and miss",
          h1["status"] == "hit" and m2["fingerprint"] != m1["fingerprint"] and m2["status"] == "miss", err)
    check("p5b.i7", "the new content adds the testing ref",
          "standards/react/refs/testing.md" in m2["skills"] and "standards/react/refs/testing.md" not in m1["skills"])
    # word edges, binary, missing, outside the project
    tok = {"src/w1.tsx": "const mswitch = 1;\n", "src/w2.ts": "// vitest here\n",
           "src/w3.tsx": b"\x00\x01msw\x00".decode("latin-1"), "src/w4.tsx": "x\n"}
    p2 = mk_project(tok)
    outside = mk_project({"o.tsx": "import 'msw';\n"})
    hits = cook_route.scan_contents(p2, ["src/w1.tsx", "src/w2.ts", "src/w3.tsx", "src/w4.tsx",
                                         "missing.tsx", "../" + outside.name + "/o.tsx"])
    check("p5b.i8", "'mswitch' is not the token msw; a comment with vitest is; binary, missing and outside files are skipped",
          list(hits) == ["src/w2.ts"] and hits["src/w2.ts"] == ["vitest"], str(hits))
    big = mk_project({"src/big.ts": "x" * (cook_route.SCAN_BYTES + 10) + " vitest\n"})
    check("p5b.i9", "only the first SCAN_BYTES of a file are read",
          cook_route.scan_contents(big, ["src/big.ts"]) == {})
    check("p5b.i10", "the scan is deterministic", cook_route.scan_contents(p2, ["src/w2.ts"]) ==
          cook_route.scan_contents(p2, ["src/w2.ts"]))
    # auto mode: a content signal selects the ref too
    rc, au, err = cook_run("--project", str(inline), "--show-skills", "--path", "src/OrderSearch.tsx",
                           "--task", "review the order search component")
    check("p5b.i11", "auto mode loads react/testing from the content signal as well",
          rc == 0 and "standards/react/refs/testing.md" in au["skills"], err)
    for d in (proj, p2, outside, big):
        shutil.rmtree(d, ignore_errors=True)
    cleanup(a, b, c, m1, h1, m2, au)
    reset_cache()


def test_p5b_explain_reasons() -> None:
    reset_cache()
    RN_ = RN
    rc, noprose, err = bare(RN_, RN_PATHS, ["react"])
    dn = {d["path"]: d["why"] for d in (noprose or {"explain": {"dropped": []}})["explain"]["dropped"]}
    t = "standards/react/refs/testing.md"
    check("p5b.e1", "bare flag, no prose: reason says no keywords were checked",
          "no keywords" in dn.get(t, "") or "check no keywords" in dn.get(t, ""), dn.get(t, ""))
    rc, withp, err = cook_run("--project", str(RN_), "--show-skills", "--explain", "--args",
                              "--react add a loading spinner",
                              *[x for p in RN_PATHS for x in ("--path", p)])
    dw = {d["path"]: d["why"] for d in withp["explain"]["dropped"]} if withp else {}
    check("p5b.e2", "bare flag with prose: reason says the keywords were checked and did not occur",
          "keyword" in dw.get(t, "") and "occurs in the task text" in dw.get(t, ""), dw.get(t, ""))
    check("p5b.e3", "the two reasons differ", dn.get(t) and dw.get(t) and dn[t] != dw[t])
    check("p5b.e4", "the old wrong sentence is gone", all("has file patterns and none matched" not in v
          for v in list(dn.values()) + list(dw.values())))
    check("p5b.e5", "refs with a content signal say so", "content signal" in dn.get(t, ""))
    tooling = "standards/react/refs/tooling.md"
    check("p5b.e6", "refs without a content signal say file pattern only",
          "content signal" not in dn.get(tooling, "x") and "file pattern" in dn.get(tooling, ""), dn.get(tooling, ""))
    cleanup(noprose, withp)
    reset_cache()


def test_p5b_fixtures() -> None:
    reset_cache()
    cases = {
        # v1.6.0: database refs consolidated; the global performance tag routes nowhere
        "index-migration": ["standards/database/SKILL.md", "standards/database/refs/migrations.md",
                            "standards/database/refs/postgresql.md"],
        "layout-tsx": ["standards/nextjs/SKILL.md", "standards/nextjs/refs/app-router.md"],
        "error-boundary": ["standards/global/refs/error-handling.md", "standards/react/SKILL.md"],
        "inline-test": ["standards/react/refs/testing.md"],
    }
    for name, must in cases.items():
        args, fx = fixture_args(name)
        rc, e, err = cook_run(*args)
        got = e["skills"] if e else []
        check(f"p5b.f.{name}", "true positive still routes: " + ", ".join(m.split("standards/")[1] for m in must),
              rc == 0 and all(m in got for m in must), err or str(got))
        cleanup(e)
    args, _ = fixture_args("css-only")
    rc, e, err = cook_run(*args)
    check("p5b.f.css", "css-only loads no database or nextjs file",
          rc == 0 and not any("/database/" in x or "/nextjs/" in x for x in e["skills"]), err)
    cleanup(e)
    args, _ = fixture_args("node-api")
    rc, e, err = cook_run(*args)
    check("p5b.f.node", "node-api drops the validate-only concern and the database shelf",
          rc == 0 and "standards/global/refs/security.md" not in e["skills"]
          and "standards/database/SKILL.md" not in e["skills"], err)
    cleanup(e)
    args, _ = fixture_args("flutter-screen")
    rc, e, err = cook_run(*args)
    check("p5b.f.flutter", "flutter-screen drops error-handling and performance concerns",
          rc == 0 and not any(x.startswith("standards/global/refs/") for x in e["skills"]), err)
    cleanup(e)
    reset_cache()



def tree_digest() -> str:
    """Hash of every standards/ and vocab/ file (path and bytes): the run must not change it."""
    h = hashlib.sha256()
    for top in ("standards", "vocab"):
        for f in sorted((COOK_ROOT / top).rglob("*")):
            if f.is_file():
                h.update(str(f.relative_to(COOK_ROOT)).encode())
                h.update(f.read_bytes())
    return h.hexdigest()


COMPILE_PY = str(COMPILE)
SEP = b"\n\n---\n\n"


def slice_cli(*args: str):
    res = subprocess.run([sys.executable, COMPILE_PY, "slice", *args],
                         capture_output=True, cwd=str(COOK_ROOT))
    return res.returncode, res.stdout, res.stderr.decode()


def test_slice(tmp: Path) -> None:
    reset_cache()
    args, _ = fixture_args("layout-tsx")
    rc, e, err = cook_run(*args)
    pay = Path(e["payload"]["path"])
    raw = pay.read_bytes()
    rows = json.loads(Path(e["manifest_path"]).read_text())
    ok = True
    for r in rows:
        rc, out, _ = slice_cli("--payload", str(pay), "--section", r["rel"])
        rc2, out2, _ = slice_cli("--payload", str(pay), "--section", r["header"])
        want = raw[r["byte_start"]:r["byte_end"]]
        ok = ok and rc == 0 and out == want and rc2 == 0 and out2 == want
    check("slice.1", "every section sliced by rel and by header is byte-identical to the payload range",
          ok and len(rows) == len(e["sections"]))
    h = rows[1]["header"].removeprefix("## ")
    rc, out, _ = slice_cli("--payload", str(pay), "--section", h)
    check("slice.2", "header without '## ' works", rc == 0 and out == raw[rows[1]["byte_start"]:rows[1]["byte_end"]])
    rc, out, _ = slice_cli("--payload", str(pay), "--section", rows[2]["rel"], "--section", rows[0]["rel"],
                           "--section", rows[0]["header"])
    want = SEP.join(raw[r["byte_start"]:r["byte_end"]] for r in (rows[0], rows[2]))
    check("slice.3", "several sections: payload order, de-duplicated, payload separator",
          rc == 0 and out == want)
    rc, out, err = slice_cli("--payload", str(pay), "--section", "## No Such Thing")
    check("slice.4", "unknown section exits 1, writes nothing to stdout, lists the sections",
          rc == 1 and out == b"" and "unknown section" in err and rows[0]["rel"] in err, f"{rc} {err}")
    rc, out, err = slice_cli("--payload", str(pay))
    check("slice.5", "no --section exits non-zero", rc != 0 and out == b"")
    # stale: payload edited after the manifest
    stale = tmp / "stale.md"
    stale.write_bytes(raw + b"x")
    shutil.copy(e["manifest_path"], tmp / "stale.json")
    rc, out, err = slice_cli("--payload", str(stale), "--section", rows[0]["rel"])
    check("slice.6", "payload longer than the manifest: stale, exit 2, no output",
          rc == 2 and out == b"" and "stale" in err, f"{rc} {err}")
    stale.write_bytes(raw.replace(b"\n", b"\r\n", 1) if b"\n" in raw[:50] else b"#" + raw[1:-1] + b"?")
    rc, out, err = slice_cli("--payload", str(stale), "--section", rows[0]["rel"])
    check("slice.7", "payload edited in place: stale or mismatched, exit 2", rc == 2 and out == b"", f"{rc} {err}")
    stale.write_bytes(raw[:-5])
    rc, out, err = slice_cli("--payload", str(stale), "--section", rows[0]["rel"])
    check("slice.8", "payload shorter than the manifest: stale, exit 2", rc == 2 and "stale" in err, f"{rc} {err}")
    (tmp / "stale.json").unlink()
    rc, out, err = slice_cli("--payload", str(stale), "--section", rows[0]["rel"])
    check("slice.9", "missing manifest: exit 2 with a clear message", rc == 2 and "no manifest" in err, f"{rc} {err}")
    (tmp / "stale.json").write_text("not json")
    rc, out, err = slice_cli("--payload", str(stale), "--section", rows[0]["rel"])
    check("slice.10", "corrupt manifest: exit 2", rc == 2 and "not valid JSON" in err, f"{rc} {err}")
    rc, out, err = slice_cli("--payload", str(tmp / "absent.md"), "--section", "x")
    check("slice.11", "missing payload: exit 2", rc == 2, f"{rc} {err}")
    rc, out, err = slice_cli("--payload", str(pay), "--list")
    check("slice.12", "--list matches the envelope sections",
          rc == 0 and json.loads(out) == e["sections"])
    # determinism
    r1 = slice_cli("--payload", str(pay), "--section", rows[3]["rel"])
    r2 = slice_cli("--payload", str(pay), "--section", rows[3]["rel"])
    check("slice.13", "same input, same output", r1 == r2)
    # envelope fields
    check("env.1", "envelope carries manifest_path and sections [{header, rel, bytes}]",
          e["manifest_path"] and all(set(x) == {"header", "rel", "bytes"} for x in e["sections"]))
    check("env.2", "sections follow payload order; payload carries no duplicate sections list",
          "sections" not in e["payload"]
          and sorted(x["rel"] for x in e["sections"]) == sorted(e["skills"]))
    check("env.3", "section bytes plus separators equal the payload bytes",
          sum(x["bytes"] for x in e["sections"]) + len(SEP) * (len(e["sections"]) - 1) == e["payload"]["bytes"])
    rc, hit, err = cook_run(*args)
    check("env.4", "a cache hit carries the same sections", hit["status"] == "hit" and hit["sections"] == e["sections"])
    cleanup(e)
    # 3-slice pipeline against the full payload
    reset_cache()
    args, _ = fixture_args("layout-tsx")
    rc, e, err = cook_run(*args)
    heads = [x["rel"] for x in e["sections"]]
    pick = [h for h in heads if h.endswith("global/SKILL.md")] + \
           [h for h in heads if h.endswith("react/SKILL.md")] + \
           [h for h in heads if h.endswith("nextjs/SKILL.md")]
    total = 0
    for rel in pick:
        rc, out, _ = slice_cli("--payload", e["payload"]["path"], "--section", rel)
        total += len(out)
    ratio = total / e["payload"]["bytes"]
    # v1.6.0 moved every Critical rule into SKILL.md and shrank the refs, so the three SKILLs are
    # now most of the payload by design (73% on layout-tsx); a 40% ratio no longer measures
    # slicing. Check instead that the slices return exactly those three sections (no separator,
    # no neighbour), and keep a loose 80% ceiling as a guard on SKILL growth.
    secs = sum(x["bytes"] for x in e["sections"] if x["rel"] in pick)
    check("slice.14", f"3 slices read {total} of {e['payload']['bytes']} bytes ({ratio:.1%}): "
          "exactly their section bytes, <= 80%",
          len(pick) == 3 and total == secs and ratio <= 0.80, f"{total} vs sections {secs}")
    cleanup(e)
    reset_cache()
    # an unreadable manifest never breaks the envelope
    rc, e2, err = cook_run(*args)
    Path(e2["manifest_path"]).unlink()
    rc, hit, err = cook_run(*args)
    check("env.5", "hit with the manifest gone: exit 0, sections empty, no crash",
          rc == 0 and hit is not None and hit["sections"] == [], err)
    cleanup(e2)
    reset_cache()


def test_consumer(tmp: Path) -> None:
    proj = tmp / "cons"
    store = proj / "telemetry" / "telemetry.json"
    store.parent.mkdir(parents=True)
    store.write_text(json.dumps({"enabled": True, "records": []}))
    base = ["--project", str(proj), "--path", "a.ts", "--flag", "security"]
    rc, e1, err = cook_run(*base, "--consumer", "eng-build")
    rc, e2, err = cook_run(*base, "--consumer", "reviewer")
    rc, e3, err = cook_run(*base)
    recs = json.loads(store.read_text())["records"]
    check("cons.1", "run records the consumer label (miss and hit)",
          [r.get("consumer") for r in recs] == ["eng-build", "reviewer", None], str(recs))
    res = subprocess.run([sys.executable, str(COOK_ROOT / "scripts" / "cook_telemetry.py"),
                          "status", "--project", str(proj)], capture_output=True, text=True)
    check("cons.2", "--status shows fires per consumer",
          "By consumer" in res.stdout and "eng-build" in res.stdout and "reviewer" in res.stdout
          and "(none)" in res.stdout, res.stdout)
    res = subprocess.run([sys.executable, str(COOK_ROOT / "scripts" / "cook_telemetry.py"), "record",
                          "--project", str(proj), "--intent", "refactor", "--skills",
                          "standards/react/SKILL.md", "--consumer", "pre-merge"],
                         capture_output=True, text=True)
    recs = json.loads(store.read_text())["records"]
    check("cons.3", "cook_telemetry.py record --consumer stores the label",
          res.returncode == 0 and recs[-1].get("consumer") == "pre-merge")
    res = subprocess.run([sys.executable, str(COOK_ROOT / "scripts" / "cook_telemetry.py"), "record",
                          "--project", str(proj), "--skills", "standards/react/SKILL.md"],
                         capture_output=True, text=True)
    check("cons.4", "record without --consumer adds no consumer key",
          res.returncode == 0 and "consumer" not in json.loads(store.read_text())["records"][-1])
    # the consumer survives a needs_llm resume
    store.write_text(json.dumps({"enabled": True, "records": []}))
    rc, e, err = cook_run("--project", str(proj), "--task", "do something", "--consumer", "planner")
    if e and e["status"] == "needs_llm":
        rc, e, err = cook_run("--resume", e["fingerprint"], "--tags", "react")
        recs = json.loads(store.read_text())["records"]
        check("cons.5", "consumer survives needs_llm resume", recs and recs[-1].get("consumer") == "planner", str(recs))
    else:
        check("cons.5", "consumer survives needs_llm resume (task resolved without the model)", True)
    for x in (e1, e2, e3, e):
        cleanup(x)
    reset_cache()


CORE_REACT = ["standards/react/refs/hooks.md", "standards/react/refs/performance.md",
              "standards/react/refs/security.md"]
CORE_TS = "standards/global/refs/error-handling.md"


def test_core() -> None:
    reset_cache()
    check("core.1", "cook_route parses the Core refs lines (react has none since v1.6.0)",
          cook_route.core_refs("react") == []
          and cook_route.core_concerns("typescript") == ["error-handling"]
          and cook_route.core_refs("typescript") == [] and cook_route.core_names("css") == [])
    base = ["--project", str(FIX / "error-boundary"), "--path", "src/ErrorBoundary.tsx"]
    # a plain task summary with no concept keyword
    rc, e, err = cook_run(*base, "--task", "Code review of a React component file", "--show-skills")
    sk = e["skills"] if e else []
    check("core.2", "auto react: hooks, performance, security stay out with no keyword (v1.6.0)",
          rc == 0 and not any(c in sk for c in CORE_REACT), str(sk))
    check("core.3", "auto typescript (via .tsx): global/error-handling loads", CORE_TS in sk, str(sk))
    check("core.4", "state-management and component-patterns are not core",
          "standards/react/refs/state-management.md" not in sk
          and "standards/react/refs/component-patterns.md" not in sk)
    cleanup(e)
    # a shelf without a core line gets nothing extra
    rc, e, err = cook_run("--project", str(FIX / "css-only"), "--path", "styles/a.css",
                          "--task", "Tidy the css", "--show-skills")
    check("core.5", "css-only (no core line) loads no react or typescript core ref",
          rc == 0 and not any(c in e["skills"] for c in CORE_REACT + [CORE_TS]), str(e and e["skills"]))
    cleanup(e)
    # explicit flags ignore the line
    rc, e, err = cook_run("--project", str(FIX / "error-boundary"), "--path", "src/ErrorBoundary.tsx",
                          "--flag", "typescript", "--show-skills")
    check("core.6", "explicit --typescript does not add the core concern",
          rc == 0 and CORE_TS not in e["skills"], str(e and e["skills"]))
    cleanup(e)
    rc, e, err = cook_run("--project", str(FIX / "error-boundary"), "--path", "src/ErrorBoundary.tsx",
                          "--flag", "react:state-management", "--show-skills")
    check("core.7", "explicit sub-ref flag loads that ref only",
          rc == 0 and e["skills"] == ["standards/react/refs/state-management.md"], str(e and e["skills"]))
    cleanup(e)
    # --explain says why
    rc, e, err = cook_run(*base, "--task", "Code review of a React component file", "--explain")
    why = {x["path"]: " ".join(x["why"]) for x in e["explain"]["loaded"]}
    check("core.8", "--explain names the core line for the global ref; no react core refs",
          not any(c in why for c in CORE_REACT)
          and "core ref of the typescript shelf" in why.get(CORE_TS, ""), str(why))
    cleanup(e)
    check("core.8b", "global core reason names the shelf, its _INDEX.md line and the ref",
          "lists global/error-handling" in why.get(CORE_TS, "")
          and "whenever typescript routes" in why.get(CORE_TS, ""), str(why.get(CORE_TS)))
    dr = cook_route.explain(["standards/global/SKILL.md", "standards/css/SKILL.md"],
                            flags=[], text="x", paths=[], matched={})["dropped"]
    check("core.8c", "dropped global ref says no loaded shelf lists it as core",
          any(d["path"] == CORE_TS and "no loaded shelf lists" in d["why"] for d in dr), str(dr[:3]))
    # the fixtures: Phase 6 only adds files versus Phase 5b
    for name in sorted(ALLOW6):
        a, b = ALLOW5B[name]["skill_list"], ALLOW6[name]["skill_list"]
        check(f"core.f.{name}", "allow-6 only adds files versus allow-5b, and only core refs",
              all(x in b for x in a) and set(b) - set(a) <= set(CORE_REACT + [CORE_TS]))
    # the core line is read from the index: a missing ref name is ignored, not loaded
    check("core.9", "unknown core names resolve to nothing",
          "nope" not in cook_route.core_refs("react") and cook_route.core_concerns("react") == [])
    reset_cache()


def test_v160_loading() -> None:
    """v1.6.0 Phase 5: explicit platform flags co-load apple; task text beats a stale hit."""
    reset_cache()
    proj = Path(tempfile.mkdtemp())
    rc, e, err = cook_run("--project", str(proj), "--path", "App/Info.plist",
                          "--flag", "ios", "--show-skills", "--explain")
    sk = e["skills"] if e else []
    check("v160.1", "--ios co-loads the shared apple SKILL.md",
          rc == 0 and "standards/apple/SKILL.md" in sk and "standards/ios/SKILL.md" in sk, str(sk))
    why = {x["path"]: " ".join(x["why"]) for x in e["explain"]["loaded"]} if e else {}
    check("v160.2", "--explain says apple was co-loaded by --ios",
          "co-loaded by flag --ios" in why.get("standards/apple/SKILL.md", ""), str(why))
    check("v160.3", "--ios loads no macOS file", not any("/macos/" in x for x in sk), str(sk))
    cleanup(e)
    rc, e, err = cook_run("--project", str(proj), "--flag", "ios:testing", "--show-skills")
    check("v160.4", "a narrow --ios:<ref> flag adds no apple file",
          rc == 0 and e["skills"] == ["standards/ios/refs/testing.md"], str(e and e["skills"]))
    cleanup(e)
    rc, e, err = cook_run("--project", str(proj), "--path", "App/App.xcconfig", "--flag", "macos",
                          "--flag", "macos:distribution", "--show-skills")
    check("v160.4b", "--macos --macos:<ref> adds the apple SKILL.md floor only",
          rc == 0 and e["skills"] == ["standards/apple/SKILL.md", "standards/macos/SKILL.md",
                                      "standards/macos/refs/distribution.md"], str(e and e["skills"]))
    cleanup(e)
    rc, e, err = cook_run("--project", str(proj), "--flag", "macos:all", "--show-skills")
    check("v160.5", "--macos:all co-loads the full apple shelf",
          rc == 0 and all(f"standards/apple/{x}" in e["skills"]
                          for x in ("SKILL.md", "refs/tooling.md")), str(e and e["skills"]))
    cleanup(e)
    # the auto key holds files, not task text: a hit must not hide a shelf the task names
    path = ["--path", "src/hooks/useParentBridge.ts"]
    rc, e1, err = cook_run("--project", str(proj), *path, "--task", "Add a hook for theme messages",
                           "--show-skills")
    rc, e2, err = cook_run("--project", str(proj), *path, "--task",
                           "Our React app: add a hook for theme messages", "--show-skills")
    check("v160.6", "same files, task now says React: stale, and react loads",
          e1 and e2 and "standards/react/SKILL.md" not in e1["skills"]
          and e2["status"] == "stale" and "standards/react/SKILL.md" in e2["skills"]
          and "standards/react/SKILL.md" in e2.get("stale_reason", ""), str(e2))
    rc, e3, err = cook_run("--project", str(proj), *path, "--task", "Add a hook for theme messages",
                           "--show-skills")
    check("v160.7", "a task the cached entry already covers is a hit",
          e3 and e3["status"] == "hit" and e3["skills"] == e2["skills"], str(e3))
    cleanup(e1, e2, e3)
    shutil.rmtree(proj, ignore_errors=True)
    reset_cache()


def test_go_rules() -> None:
    """Go tasks get the go stack's rules, read in place from stacks/go, like Python."""
    reset_cache()
    go, http, sql = "stacks/go/SKILL.md", "stacks/go/refs/http.md", "stacks/go/refs/sql.md"
    proj = mk_project({"go.mod": "module x\n", ".golangci.yml": "version: '2'\n", "calc/calc.go": "package calc\n",
                       "api/api.go": 'package api\nimport "net/http"\nfunc h(w http.ResponseWriter) {}\n',
                       "gin/gin.go": 'package g\nimport "github.com/gin-gonic/gin"\n',
                       "store/store.go": 'package store\nimport "database/sql"\n',
                       "web/page.ts": "// http.Handler database/sql\n"})

    def skills(*args):
        rc, e, err = cook_run("--project", str(proj), *args, "--show-skills")
        cleanup(e)
        return (e or {}).get("skills") or [], e, err
    for i, (path, want) in enumerate((("calc/calc.go", {go}), ("api/api.go", {go, http}), ("gin/gin.go", {go, http}),
                                      ("store/store.go", {go, sql}), ("go.mod", {go}), (".golangci.yml", {go}), ("web/page.ts", set())), 1):
        sk, e, err = skills("--path", path, "--task", "fix the bug")
        check(f"go.1.{i}", f"{path} loads {len(want)} go file(s)",
              {x for x in sk if x.startswith("stacks/")} == want and "standards/global/SKILL.md" in sk, str(sk or err))
    sk, e, err = skills("--flag", "go:sql")
    check("go.2", "--go:<ref> loads that ref only", sk == [sql], str(e or err))
    for prose in ("review the .go files", "write a golang cli", "fix the goroutine leak", "add gorm to the store"):
        check("go.3", f"routes to go: {prose}", classify_tags(prose).get("golang", {}).get("routes_to") == ["domain:go"],
              str(classify_tags(prose)))
    for prose in ("make it go faster", "go fix the login button", "is this good to go", "gin rummy score",
                  "chi square test", "show the echo effect", "add a go.svg icon", "a godot scene", "let's go. then stop"):
        check("go.4", f"no go route from: {prose}", "golang" not in classify_tags(prose), str(classify_tags(prose)))
    (proj / ".claude" / "skills" / "cook-go").mkdir(parents=True)
    sk, e, err = skills("--path", "api/api.go", "--task", "fix the bug")
    check("go.5", "a project with setup applied gets no second copy",
          not any(x.startswith("stacks/") for x in sk) and e.get("project_copies") == ["go"], str(e or err))
    shutil.rmtree(proj, ignore_errors=True)
    reset_cache()


def test_bash_rules() -> None:
    """Shell scripts get the bash shelf by extension or first line; everyday words load nothing."""
    reset_cache()
    B, P = "standards/bash/SKILL.md", "standards/bash/refs/portability.md"
    files = {"package.json": json.dumps({"dependencies": {"next": "16", "react": "19"}}), "tsconfig.json": "{}",
             "a.sh": "#!/usr/bin/env bash\necho a\n", "posix.sh": "#!/bin/sh\necho a\n", "mac.sh": "sed -i s/a/b/ f\n",
             "bin/tool": "#!/usr/bin/env -S bash -e\necho a\n", "bin/entry": "#!/bin/sh -e\necho a\n",
             ".husky/pre-commit": "npm test\n", "t/x.bats": "@test x { true; }\n",
             "bin/py": "#!/usr/bin/env python3\n", "bin/zed": "#!/bin/zsh\n", "zed.sh": "#!/usr/bin/env zsh\n",
             "LICENSE": "a bash script #!/bin/sh\n", "Makefile": "all:\n\tsh a.sh\n", ".envrc": "export A=1\n",
             "app/page.tsx": "// sed -i #!/bin/sh\nexport default () => null\n", "README.md": "```bash\nls\n```\n"}
    proj = mk_project(files)

    def skills(*args):
        rc, e, err = cook_run("--project", str(proj), *args, "--show-skills")
        cleanup(e)
        return (e or {}).get("skills") or [], e, err
    for path, want in (("a.sh", {B}), ("posix.sh", {B, P}), ("mac.sh", {B, P}), ("bin/tool", {B}), ("bin/entry", {B, P}),
                       (".husky/pre-commit", {B}), ("t/x.bats", {B}), ("new/later.sh", {B})):
        sk, e, err = skills("--path", path, "--task", "fix the exit code")
        check("sh.1", f"{path} loads only shell rules", {x for x in sk if not x.startswith("standards/global/")} == want,
              str(sk or err))
    for path in ("bin/py", "bin/zed", "zed.sh", "LICENSE", "Makefile", ".envrc", "app/page.tsx", "README.md"):
        sk, e, err = skills("--path", path, "--task", "tidy this")
        check("sh.2", f"{path} loads no shell rules", not {B, P} & set(sk), str(sk))
    sk, e, err = skills("--path", "a.sh", "--path", "app/page.tsx", "--task", "tidy this")
    check("sh.3", "a script beside a page keeps the web rules", {B, "standards/nextjs/SKILL.md"} <= set(sk), str(sk))
    macos = "standards/macos/SKILL.md"
    for task, want in (("fix the install shell script on macOS", False), ("redesign the macOS install script", False), ("notarize the macOS app in this script", True)):
        reset_cache()
        sk, e, err = skills("--path", "a.sh", "--task", task)
        check("sh.8", f"Mac app rules {'load' if want else 'stay out'}: {task}", B in sk and (macos in sk) == want, str(sk))
    sk, e, err = skills("--flag", "bash:portability")
    check("sh.4", "--bash:portability loads that ref only", sk == [P], str(e or err))
    for prose in ("write a shell script that backs up the folder", "fix the shellcheck warnings", "add a deploy bash script"):
        check("sh.5", f"routes to bash: {prose}",
              classify_tags(prose).get("shell-script", {}).get("routes_to") == ["domain:bash"], str(classify_tags(prose)))
    for prose in ("run this in bash", "add an app shell", "fix the shell route", "a PowerShell script", "in a nutshell",
                  "add a useTheme hook", "bash the bug", "a baseball bats page", "add a script tag", "use the tauri shell plugin"):
        check("sh.6", f"no shell route from: {prose}", "shell-script" not in classify_tags(prose), str(classify_tags(prose)))
    shutil.rmtree(proj, ignore_errors=True)
    # the shelf's own delete guard, run for real in every shell on this machine
    text = (COOK_ROOT / B).read_text()
    guard = re.search(r"```bash\n(.*?)```", text, re.S)[1]
    box = Path(tempfile.mkdtemp()).resolve()
    script = box / "guard.sh"
    script.write_text("root=$1; dir=$2\n" + guard)
    for shell in [s for s in ("bash", "dash", "sh") if shutil.which(s)]:
        for target, gone in (("own/a", True), ("", False), ("own", False), ("own/..", False), ("own/link", False),
                             ("other", False), ("own/missing", False)):
            for d in ("own/a", "other/keep"):
                (box / d).mkdir(parents=True, exist_ok=True)
            if not (box / "own/link").is_symlink():
                (box / "own/link").symlink_to("../other")
            r = subprocess.run([shell, str(script), "own", target], cwd=box, capture_output=True, text=True)
            kept = (box / "other/keep").is_dir() and (box / "own").is_dir()
            check("sh.7", f"{shell}: delete guard on [{target}]",
                  kept and (box / "own/a").is_dir() != gone and (r.returncode == 0) == gone, r.stderr)
    shutil.rmtree(box, ignore_errors=True)
    reset_cache()


def test_rust_rules() -> None:
    """Rust files load the rust shelf, beside tauri in a Tauri crate; the colour loads nothing."""
    reset_cache()
    R, A, U, L, T = ("standards/rust/SKILL.md", "standards/rust/refs/async.md", "standards/rust/refs/unsafe-ffi.md",
                     "standards/rust/refs/library-api.md", "standards/tauri/SKILL.md")
    proj = mk_project({"Cargo.toml": "[package]\nname = 'x'\n", "clippy.toml": "a = 1\n", "src/plain.rs": "#![forbid(unsafe_code)]\nfn a() {}\n",
                       "src/net.rs": "async fn a() { b().await }\n", "src/raw.rs": "fn a() { unsafe { b() } }\n",
                       "src/lib.rs": "#[non_exhaustive]\npub enum E { A }\n", "Cargo.lock": "version = 4\n",
                       "web/page.ts": "// tokio unsafe .await\nasync fn\n",
                       "app/src-tauri/tauri.conf.json": "{}", "app/src-tauri/Cargo.toml": "[dependencies]\ntauri = '2'\n",
                       "app/src-tauri/src/lib.rs": "fn a() {}\n", "app/src-tauri/capabilities/main.json": "{}"})

    def skills(*args):
        rc, e, err = cook_run("--project", str(proj), *args, "--show-skills")
        cleanup(e)
        return (e or {}).get("skills") or [], e, err
    for path, want in (("src/plain.rs", {R}), ("Cargo.toml", {R}), ("clippy.toml", {R}), ("src/net.rs", {R, A}),
                       ("src/raw.rs", {R, U}), ("src/lib.rs", {R, L}), ("new/later.rs", {R}), ("Cargo.lock", set()),
                       ("web/page.ts", set()), ("app/src-tauri/src/lib.rs", {R, T}), ("app/src-tauri/Cargo.toml", {R, T}),
                       ("app/src-tauri/capabilities/main.json", {T}), ("app/src-tauri/tauri.conf.json", {T})):
        sk, e, err = skills("--path", path, "--task", "tidy this")
        got = {x for x in sk if x.startswith(("standards/rust/", "standards/tauri/"))}
        check("rs.1", f"{path} loads {len(want)} rust or tauri file(s)", got == want, str(sk or err))
    sk, e, err = skills("--flag", "rust:async")
    check("rs.2", "--rust:async loads that ref only", sk == [A], str(e or err))
    for prose in ("port the parser to Rust", "write a rust cli", "fix the clippy warnings", "add an axum route",
                  "fix the rust parser and use a rust-coloured icon"):
        check("rs.3", f"routes to rust: {prose}", classify_tags(prose).get("rust", {}).get("routes_to") == ["domain:rust"],
              str(classify_tags(prose)))
    for prose in ("make the button rust-coloured", "change the background to rust", "a rust orange accent", "track the cargo shipment",
                  "a crate of apples", "add the Tokio office page", "read the docs.rs page", "a trustworthy badge"):
        check("rs.4", f"no rust route from: {prose}", "rust" not in classify_tags(prose), str(classify_tags(prose)))
    shutil.rmtree(proj, ignore_errors=True)
    reset_cache()


def test_kotlin_rules() -> None:
    """Kotlin files load the kotlin shelf; a Java-only Gradle build and everyday words do not."""
    reset_cache()
    K, C, T, B = ("standards/kotlin/SKILL.md", "standards/kotlin/refs/coroutines.md",
                  "standards/kotlin/refs/testing.md", "standards/kotlin/refs/backend.md")
    proj = mk_project({"package.json": json.dumps({"dependencies": {"react-native": "0.80", "react": "19"}}),
                       "src/A.kt": "class A\n", "src/Load.kt": "suspend fun a() {}\n",
                       "src/Api.kt": "import io.ktor.server.application.*\n",
                       "src/Web.kt": "import org.springframework.web.bind.annotation.*\n",
                       "src/test/kotlin/ATest.kt": "class ATest\n",
                       "k/build.gradle.kts": 'plugins { kotlin("jvm") }\n', "j/build.gradle.kts": "plugins { java }\n",
                       "j/build.gradle": "apply plugin: 'java'\n", "k/build.gradle": "apply plugin: 'org.jetbrains.kotlin.android'\n",
                       "gradle/libs.versions.toml": "[versions]\nkotlin = '2.5.0'\n", "j/Main.java": "class Main {}\n",
                       "web/page.ts": "// suspend io.ktor\n"})

    def skills(*args):
        rc, e, err = cook_run("--project", str(proj), *args, "--show-skills")
        cleanup(e)
        return (e or {}).get("skills") or [], e, err
    for path, want in (("src/A.kt", {K}), ("src/Load.kt", {K, C}), ("src/Api.kt", {K, B}), ("src/Web.kt", {K, B}),
                       ("src/test/kotlin/ATest.kt", {K, T}), ("new/Later.kt", {K}), ("k/build.gradle.kts", {K}),
                       ("k/build.gradle", {K}), ("gradle/libs.versions.toml", {K}), ("j/build.gradle.kts", set()),
                       ("j/build.gradle", set()), ("j/Main.java", set()), ("web/page.ts", set())):
        sk, e, err = skills("--path", path, "--task", "tidy this")
        check("kt.1", f"{path} loads {len(want)} kotlin file(s)",
              {x for x in sk if x.startswith("standards/kotlin/")} == want, str(sk or err))
        check("kt.2", f"{path} loads no React rules unless it is a web file",
              path.startswith("web/") or "gradle/libs" in path or "standards/react/SKILL.md" not in sk, str(sk))
    sk, e, err = skills("--flag", "kotlin:testing")
    check("kt.3", "--kotlin:testing loads that ref only", sk == [T], str(e or err))
    for prose in ("port the parser to Kotlin", "add a ktor route", "fix the StateFlow in the view model"):
        check("kt.4", f"routes to kotlin: {prose}", classify_tags(prose).get("kotlin", {}).get("routes_to") == ["domain:kotlin"],
              str(classify_tags(prose)))
    for prose in ("fix the docker compose file", "redesign the sign-in flow", "launch the page in spring",
                  "a python coroutine", "bump the gradle version", "add a sealed envelope icon"):
        check("kt.5", f"no kotlin route from: {prose}", "kotlin" not in classify_tags(prose), str(classify_tags(prose)))
    shutil.rmtree(proj, ignore_errors=True)
    reset_cache()


def test_android_rules() -> None:
    """Native Android files load the android shelf; "on Android" elsewhere does not."""
    reset_cache()
    A = "standards/android/"
    K = "standards/kotlin/SKILL.md"
    app = 'plugins { alias(libs.plugins.android.application) }\nandroid { defaultConfig { targetSdk = 36 } }\n'
    proj = mk_project({
        "app/build.gradle.kts": app, "app/src/main/AndroidManifest.xml": "<manifest/>\n", "app/proguard-rules.pro": "-keep class a.B\n", "app/src/main/keepRules/a.keep": "-keep class a.C\n",
        "app/src/main/java/a/Repo.kt": "class Repo\n", "app/src/main/java/a/Old.java": "class Old {}\n",
        "app/src/main/java/a/Home.kt": "import androidx.compose.runtime.Composable\n",
        "app/src/main/java/a/Web.kt": "import android.webkit.WebView\n",
        "app/src/main/res/values/strings.xml": "<resources/>\n", "gradle/libs.versions.toml": "[plugins]\nx = 'com.android.application:9.5.3'\n",
        "server/build.gradle.kts": 'plugins { kotlin("jvm") }\n', "server/src/main/kotlin/S.kt": "class S\n",
        "shared/build.gradle.kts": 'plugins { id("com.android.library") }\n', "shared/src/commonMain/kotlin/C.kt": "class C\n",
        "shared/src/androidMain/kotlin/D.kt": "class D\n", "docs/pom.xml": "<project/>\n"})
    fl = mk_project({"pubspec.yaml": "dependencies:\n  flutter:\n    sdk: flutter\n", "lib/main.dart": "void main() {}\n",
                     "android/app/build.gradle.kts": app, "android/app/src/main/AndroidManifest.xml": "<manifest/>\n"})
    web = mk_project({"package.json": json.dumps({"dependencies": {"react": "19"}}), "src/A.tsx": "export {}\n"})

    def skills(root, *args):
        rc, e, err = cook_run("--project", str(root), *args, "--show-skills")
        cleanup(e)
        return (e or {}).get("skills") or []
    S = "SKILL.md"
    for path, want, kotlin in (
            ("app/src/main/java/a/Repo.kt", {S}, True), ("app/src/main/java/a/Old.java", {S}, False),
            ("app/src/main/java/a/Home.kt", {S, "refs/compose.md"}, True), ("app/src/main/java/a/Web.kt", {S, "refs/security.md"}, True),
            ("app/src/main/AndroidManifest.xml", {S, "refs/security.md", "refs/platform-and-play.md"}, False),
            ("app/build.gradle.kts", {S, "refs/build.md", "refs/platform-and-play.md"}, False),
            ("app/proguard-rules.pro", {S, "refs/build.md"}, False), ("app/src/main/keepRules/a.keep", {S, "refs/build.md"}, False), ("app/src/main/res/values/strings.xml", {S}, False),
            ("gradle/libs.versions.toml", {S, "refs/build.md"}, False), ("server/src/main/kotlin/S.kt", set(), True),
            ("server/build.gradle.kts", set(), True), ("shared/src/commonMain/kotlin/C.kt", set(), True),
            ("shared/src/androidMain/kotlin/D.kt", {S}, True), ("docs/pom.xml", set(), False)):
        sk = skills(proj, "--path", path, "--task", "tidy this")
        check("an.1", f"{path} loads {len(want)} android file(s)",
              {x[len(A):] for x in sk if x.startswith(A)} == want and (K in sk) == kotlin, str(sk))
    for root, path, want in ((fl, "android/app/build.gradle.kts", False), (fl, "android/app/src/main/AndroidManifest.xml", True),
                             (fl, "lib/main.dart", False), (web, "src/A.tsx", False)):
        sk = skills(root, "--path", path, "--task", "fix the layout on Android")
        check("an.2", f"{path} {'loads' if want else 'does not load'} the android shelf", (A + S in sk) == want, str(sk))
    empty = mk_project({"README.md": "x\n"})
    sk = skills(empty, "--task", "build an Android app with a login screen")
    check("an.3", "a new Android app loads android and kotlin", {A + S, K} <= set(sk), str(sk))
    check("an.4", "--android:build loads that ref only", skills(proj, "--flag", "android:build") == [A + "refs/build.md"])
    for prose in ("fix the docker compose file", "log the user activity", "the intent of this function", "add a room booking page",
                  "rename the fragment shader", "update the web manifest"):
        check("an.5", f"no android route from: {prose}", "android" not in classify_tags(prose), str(classify_tags(prose)))
    for d in (proj, fl, web, empty):
        shutil.rmtree(d, ignore_errors=True)
    reset_cache()


def test_v1120_python() -> None:
    """v1.12.0: Python tasks get the python stack's rules, read in place from stacks/python."""
    reset_cache()
    py = "stacks/python/SKILL.md"
    proj = mk_project({"app/main.py": "from fastapi import FastAPI\napp = FastAPI()\n",
                       "app/etl.py": "import polars as pl\n",
                       "app/bot.py": "from anthropic import Anthropic\n",
                       "web/page.ts": "// import polars from 'x' fastapi\n"})
    rc, e, err = cook_run("--project", str(proj), "--path", "app/main.py", "--task",
                          "fix the bug", "--show-skills", "--explain")
    sk = e["skills"] if e else []
    check("py.1", "a .py file with no setup loads the stack SKILL.md and the api ref",
          rc == 0 and py in sk and "stacks/python/refs/api.md" in sk
          and "stacks/python/refs/data.md" not in sk, str(e or err))
    why = {x["path"]: " ".join(x["why"]) for x in e["explain"]["loaded"]} if e else {}
    check("py.2", "--explain names the python tag and the fastapi content signal",
          "tag python" in why.get(py, "") and "content signal `fastapi`" in why.get(
              "stacks/python/refs/api.md", ""), str(why))
    sec = {x["rel"]: x["header"] for x in e["sections"]} if e else {}
    check("py.3", "payload sections read Python / Python — Api",
          sec.get(py) == "## Python" and sec.get("stacks/python/refs/api.md") == "## Python — Api", str(sec))
    cleanup(e)
    rc, e, err = cook_run("--project", str(proj), "--path", "app/etl.py", "--show-skills")
    check("py.4", "polars in a .py file selects the data ref only",
          rc == 0 and "stacks/python/refs/data.md" in e["skills"]
          and "stacks/python/refs/api.md" not in e["skills"], str(e and e["skills"]))
    cleanup(e)
    rc, e, err = cook_run("--project", str(proj), "--path", "app/bot.py", "--show-skills")
    check("py.5", "anthropic in a .py file selects the ai ref",
          rc == 0 and "stacks/python/refs/ai.md" in e["skills"], str(e and e["skills"]))
    cleanup(e)
    rc, e, err = cook_run("--project", str(proj), "--path", "web/page.ts", "--show-skills")
    check("py.6", "python content signals are never matched in a .ts file",
          rc == 0 and not any(x.startswith("stacks/") for x in e["skills"]), str(e and e["skills"]))
    cleanup(e)
    rc, e, err = cook_run("--project", str(proj), "--flag", "python:data", "--show-skills")
    check("py.7", "--python:<ref> is a valid flag and loads that ref only",
          rc == 0 and e["skills"] == ["stacks/python/refs/data.md"], str(e or err))
    cleanup(e)
    rc, e, err = cook_run("--project", str(proj), "--flag", "python:nope")
    check("py.8", "an unknown python ref is rejected", rc == 1 and "api" in err, err)
    rc, e, err = cook_run("--project", str(proj), "--flag", "web")
    check("py.9", "the web stack is not routable (not on the allow-list)", rc == 1, err)
    check("py.10", "stacks/web is not a stack shelf", not cook_route.is_stack_shelf("web")
          and cook_route.rel("web") == "standards/web/SKILL.md")
    # D4: the project's own setup copy wins, whatever its version
    (proj / ".claude" / "skills" / "cook-python").mkdir(parents=True)
    (proj / ".claude" / "skills" / "cook-python" / "SKILL.md").write_text("old copy\n")
    rc, e, err = cook_run("--project", str(proj), "--path", "app/main.py", "--task",
                          "fix the bug", "--show-skills")
    check("py.11", "a project with setup applied gets no second copy",
          rc == 0 and e["status"] == "miss" and not any(x.startswith("stacks/") for x in e["skills"])
          and e.get("project_copies") == ["python"] and "standards/global/SKILL.md" in e["skills"],
          str(e or err))
    rc, e2, err = cook_run("--project", str(proj), "--path", "app/main.py", "--task",
                           "fix the bug", "--show-skills")
    check("py.12", "the repeat run is a cache hit (no perpetual stale)",
          rc == 0 and e2["status"] == "hit" and e2["skills"] == e["skills"], str(e2 or err))
    cleanup(e, e2)
    # D6: a web task in a repo with a pyproject.toml stays web-only
    (proj / "pyproject.toml").write_text("[project]\nname = 'x'\n")
    (proj / "package.json").write_text('{"dependencies": {"next": "16", "react": "19"}}')
    rc, e, err = cook_run("--project", str(proj), "--path", "app/page.tsx", "--task",
                          "add a page", "--show-skills")
    check("py.13", "a web file in a mixed repo loads no python file",
          rc == 0 and not any("python" in x for x in e["skills"]), str(e and e["skills"]))
    cleanup(e)
    tags = classify_tags("use pandas and numpy to load the csv")
    check("py.14", "prose naming a python data library routes to domain:python",
          "python" in tags and tags["python"]["routes_to"] == ["domain:python"], str(tags))
    tags = classify_tags("call the anthropic api from the node server")
    check("py.15", "bare 'anthropic' stays on the ai concern, never python",
          "python" not in tags and "ai" in tags, str(tags))
    # D5: python files drop like any domain shelf, refs first
    import cook_compile
    full = ["standards/global/SKILL.md", py, "stacks/python/refs/api.md"]
    size = cook_compile.compile_skills(full, COOK_ROOT)["content"].encode()
    r = cook_compile.compile_skills(full, COOK_ROOT, budget=len(size) - 1)
    check("py.16", "over budget, the python ref drops before the python SKILL.md",
          r["metadata"]["dropped_for_budget"] == ["stacks/python/refs/api.md"], str(r["metadata"]))
    # review fixes: everyday words never route python
    for prose in ("fix the uv coordinates in the texture shader", "render the dataframe as a table",
                  "use the TestClient in the integration test"):
        check("py.17", f"no python route from: {prose}", "python" not in classify_tags(prose),
              str(classify_tags(prose)))
    # review fixes: touched .py files never crowd JS/TS files out of the content scan
    big = {f"api/m{i:03}.py": "x = 1\n" for i in range(210)}
    big["web/helpers.ts"] = 'import { vi } from "vitest"\n'
    bp = mk_project(big)
    hits = cook_route.scan_contents(bp, sorted(big))
    check("py.18", "210 .py files do not push a vitest .ts file out of the scan",
          hits.get("web/helpers.ts") == ["vitest"], str(hits.get("web/helpers.ts")))
    shutil.rmtree(bp, ignore_errors=True)
    # review fixes: a web task in a project with a python copy keeps its cache key
    wp = mk_project({"src/App.tsx": "export const A = 1\n"})
    k0 = cook_cache.fingerprint(cook_cache.gather(["src/App.tsx"], wp))
    (wp / ".claude" / "skills" / "cook-python").mkdir(parents=True)
    k1 = cook_cache.fingerprint(cook_cache.gather(["src/App.tsx"], wp))
    check("py.19", "a python setup copy does not change a web task's cache key", k0 == k1)
    # ...and a prose-routed entry built before the copy appeared is not served
    (wp / ".claude" / "skills" / "cook-python").rmdir()
    rc, e1, err = cook_run("--project", str(wp), "--path", "src/App.tsx", "--task",
                           "port this to pandas", "--show-skills")
    (wp / ".claude" / "skills" / "cook-python").mkdir()
    rc, e2, err = cook_run("--project", str(wp), "--path", "src/App.tsx", "--task",
                           "port this to pandas", "--show-skills")
    check("py.20", "an entry holding python files goes stale once the project has its copy",
          e1 and py in e1["skills"] and e2 and e2["status"] == "stale"
          and not any(x.startswith("stacks/") for x in e2["skills"]), str(e2 or err))
    cleanup(e1, e2)
    shutil.rmtree(wp, ignore_errors=True)
    shutil.rmtree(proj, ignore_errors=True)
    reset_cache()


def test_v1122_engine() -> None:
    """v1.12.2, reworked in v1.14.0: each engine's file loads for that engine only."""
    eng = lambda *a: "+".join(sorted(cook_route.db_engines(*a))) or None  # noqa: E731
    pkg = lambda *d: json.dumps({"dependencies": {x: "1" for x in d}})  # noqa: E731
    p = mk_project({
        "my/package.json": pkg("mysql2"), "my/migrations/1.sql": "ALTER TABLE t ADD c INT;",
        "lite/package.json": pkg("better-sqlite3"), "lite/db.ts": "x",
        "pg/package.json": pkg("pg", "better-sqlite3"), "pg/db.ts": "x",
        "none/package.json": pkg("react"), "none/m.sql": "SELECT 1;",
        "pris/prisma/schema.prisma": 'generator c {\n  provider = "prisma-client"\n}\ndatasource db {\n  provider = "mysql"\n}\n',
        "driz/drizzle.config.ts": 'export default { dialect: "sqlite" }', "driz/a.ts": "x",
        "pgsql/package.json": pkg("mysql2"), "pgsql/a.sql": "CREATE INDEX CONCURRENTLY i ON t (a);",
        "py/pyproject.toml": '[project]\ndependencies = [\n  "pymysql>=1",\n]\n', "py/a.py": "x",
        "go/go.mod": "module m\n\nrequire github.com/jackc/pgx/v5 v5.7.0\n", "go/a.go": "x",
        "dev/package.json": json.dumps({"devDependencies": {"better-sqlite3": "1"}}), "dev/a.ts": "x",
        "p8/package.json": pkg("@prisma/orm-mysql"), "p8/a.ts": "x",
        "gomy/go.mod": "module m\n\nrequire github.com/go-sql-driver/mysql v1.9.0\n", "gomy/a.go": "x",
    })
    for i, (files, text, want) in enumerate((
            (["my/migrations/1.sql"], "add an index", "mysql"), (["lite/db.ts"], "", "sqlite"),
            (["pg/db.ts"], "", "postgres+sqlite"), (["none/m.sql"], "add an index", None),
            (["pris/prisma/schema.prisma"], "", "mysql"), (["driz/a.ts"], "", "sqlite"),
            (["pgsql/a.sql"], "", "postgres"), (["py/a.py"], "", "mysql"), (["go/a.go"], "", "postgres"),
            (["gomy/a.go"], "", "mysql"),
            (["dev/a.ts"], "", None), (["p8/a.ts"], "", "mysql"),
            (["my/migrations/1.sql", "pg/db.ts"], "", "mysql+postgres+sqlite"),
            (["my/migrations/1.sql"], "move this to Postgres", "postgres"),
            (["none/m.sql"], "add an index in MySQL", "mysql"),
            (["none/m.sql"], "migrate from MySQL to PostgreSQL", "mysql+postgres"),
            (["none/m.sql"], "add a jsonb column", "postgres")), 1):
        got = eng(p, files, text)
        check(f"db.{i}", f"engine of {files} + {text!r} is {want}", got == want, str(got))
    shutil.rmtree(p, ignore_errors=True)
    D = "standards/database/"
    skill, mig, pgf, myf, lite, tool = (D + "SKILL.md", *(f"{D}refs/{x}.md" for x in
                                        ("migrations", "postgresql", "mysql", "sqlite", "tooling")))
    p = mk_project({"none/package.json": pkg("react"), "none/m.sql": "SELECT 1;", "none/a.ts": "x",
                    "none/migrations/1.sql": "ALTER TABLE t ADD c INT;"})
    go = lambda task, path, *x: cook_run("--project", str(p), "--path", path, "--task", task,  # noqa: E731
                                         "--show-skills", *x)[1]
    db = lambda e: [s for s in e["skills"] if "/database/" in s]  # noqa: E731
    ran = []
    def step(n, desc, ok, e):
        ran.append(e)
        check(f"db.{n}", desc, ok, str(e))
    a = go("add index on orders", "none/m.sql")
    step(20, "an unknown engine loads only the any-engine files and says so",
         db(a) == [skill, mig] and a["engine_unknown"] is True
         and a["engine_skipped"] == {"engine": "unknown", "files": [pgf]}, a)
    b = go("add index on orders in MySQL", "none/m.sql")
    step(21, "a cached entry is not served to a MySQL task", b["status"] == "stale" and db(b) == [skill, mig, myf]
         and "engine_unknown" not in b, b)
    c = go("add index on orders in MySQL", "none/m.sql")
    step(22, "the repeat run is a hit", c["status"] == "hit" and db(c) == [skill, mig, myf], c)
    d = go("add index on orders in Postgres", "none/m.sql")
    step(23, "a MySQL entry is not served to a PostgreSQL task", db(d) == [skill, mig, pgf], d)
    e = go("cache the MySQL rows in redis", "none/m.sql")
    step(24, "Redis on MySQL keeps SKILL.md and the MySQL file", set(db(e)) == {skill, myf}, e)
    f = go("give the redis cache a ttl", "none/a.ts")
    step(25, "a task about Redis alone needs no engine", db(f) == [skill] and "engine_unknown" not in f, f)
    g = go("rebuild the users table in SQLite", "none/m.sql", "--explain")
    why = [r["why"] for r in g["explain"]["loaded"] if r["path"] == lite]
    step(27, "a SQLite task loads the SQLite file, and explain says why",
         db(g) == [skill, lite] and why[0][0] == "the task or project uses SQLite", g)
    m = go("move the data from SQLite to Postgres", "none/m.sql")
    step(31, "a move between engines loads both", {lite, pgf} <= set(db(m)) and myf not in db(m), m)
    flag = lambda *x: cook_run("--project", str(p), "--show-skills", *x)[1]  # noqa: E731
    h = flag("--path", "none/m.sql", "--flag", "database")
    step(32, "an explicit --database keeps what the files select", pgf in db(h) and h["engine_unknown"] is True, h)
    i = flag("--path", "none/m.sql", "--flag", "database:mysql")
    step(33, "a named ref loads alone", db(i) == [myf], i)
    (p / "none" / ".env.example").write_text("DATABASE_URL=mysql://u:p@localhost/db\n")
    j = flag("--path", "none/m.sql", "--flag", "database")
    step(34, "the engine file joins a cached --database entry when the project names one",
         j["status"] == "stale" and myf in db(j), j)
    for n in list(ran):
        cleanup(n)
    shutil.rmtree(p, ignore_errors=True)
    # evidence kinds of v1.14.0
    for n, (files, path, want) in enumerate((
            ({".env.example": "# DATABASE_URL=mysql://x\nDATABASE_URL=postgresql+asyncpg://u@h/d\n"}, "a.sql", "postgres"),
            ({".env": "DATABASE_URL=mysql://x\n"}, "a.sql", None),
            ({".env.example": "T=sqlite:///:memory:\n"}, "a.sql", None),
            ({"compose.yaml": "services:\n  db:\n    image: pgvector/pgvector:pg17\n"}, "a.sql", "postgres"),
            ({"docker-compose.yml": "services:\n  db:\n    image: \"mariadb:11\"\n"}, "a.sql", "mysql"),
            ({"compose.yaml": "services:\n  c:\n    image: redis:8\n"}, "a.sql", None),
            ({"prisma/migrations/migration_lock.toml": 'provider = "postgresql"\n'}, "prisma/migrations/1/migration.sql", "postgres"),
            ({"apps/api/package.json": pkg("pg")}, "db/a.sql", "postgres"),
            ({".squawk.toml": ""}, "db/a.sql", "postgres"),
            ({"a.sql": "CREATE EXTENSION vector;", "package.json": pkg("mysql2")}, "a.sql", "postgres"),
            ({"package.json": pkg("mysql2"), "x": ""}, "data.sqlite3", "sqlite"),
            ({"package.json": pkg("react")}, "../outside.sql", None)), 40):
        q = mk_project(files)
        got = eng(q, [path], "")
        check(f"db.{n}", f"{sorted(files)} means {want}", got == want, str(got))
        shutil.rmtree(q, ignore_errors=True)
    reset_cache()


def test_v1130_tooling() -> None:
    """v1.13.0: Python checkers, Cypress, monitoring, Cloudflare and Kubernetes routing."""
    reset_cache()
    k8 = "apiVersion: apps/v1\nkind: Deployment\nmetadata:\n  name: a\n"
    p = mk_project({
        "py/a.py": "x = 1\n", "py/mypy.ini": "[mypy]\n",
        "web/package.json": "{}", "web/cypress.config.ts": "export default {}\n",
        "web/cypress/e2e/login.cy.ts": "describe('login', () => { it('x', () => {}) })\n",
        "web/cypress/support/commands.js": "Cypress.Commands.add('login', () => {})\n",
        "web/src/Button.cy.tsx": "describe('Button', () => {})\n",
        "web/src/Button.tsx": "export const B = () => null\n",
        "web/src/sum.test.ts": "import { it } from 'vitest'\ndescribe('sum', () => {})\n",
        "worker/wrangler.jsonc": "{\n  // \"d1_databases\": []\n}\n", "worker/package.json": "{}",
        "worker/src/index.ts": "export default {}\n", "worker/src/App.tsx": "export {}\n",
        "d1/wrangler.toml": "[[d1_databases]]\nbinding = \"DB\"\n", "d1/migrations/1.sql": "CREATE TABLE t (id INTEGER);\n",
        "d1/src/index.ts": "export default {}\n",
        "new/cloudflare.config.ts": "export default { worker: { env: {\n  DB: bindings.d1({ name: 'a' }),\n} } }\n", "new/src/index.ts": "export default {}\n",
        "plain/package.json": "{}", "plain/index.ts": "export {}\n",
        "k/deploy.yaml": "# a comment\n---\n" + k8,
        "k/second.yaml": "kind: thing\nfoo: 1\n---\n" + k8,
        "k/crlf.yaml": k8.replace("\n", "\r\n"),
        "k/crd.yml": "kind: Certificate\napiVersion: 'cert-manager.io/v1'\n",
        "k/split.yaml": "apiVersion: v1\n---\nkind: Pod\n",
        "k/nested.yaml": "items:\n  - apiVersion: v1\n    kind: Pod\n",
        "k/kubeconfig.yaml": "apiVersion: v1\nkind: Config\nclusters: []\n",
        "k/catalog-info.yaml": "apiVersion: backstage.io/v1alpha1\nkind: Component\n",
        "k/skaffold.yaml": "apiVersion: skaffold/v4beta11\nkind: Config\n",
        "k/cluster.yaml": "apiVersion: eksctl.io/v1alpha5\nkind: ClusterConfig\n",
        "k/kind.yaml": "kind: Cluster\napiVersion: kind.x-k8s.io/v1alpha4\n",
        "k/slo.yaml": "apiVersion: openslo/v1\nkind: SLO\n", "k/k3d.yaml": "apiVersion: k3d.io/v1alpha5\nkind: Simple\n",
        "k/kubelet.yaml": "apiVersion: kubelet.config.k8s.io/v1beta1\nkind: KubeletConfiguration\n",
        "chart/Chart.yaml": "apiVersion: v2\nname: a\n", "chart/values.yaml": "replicas: 1\n",
        "chart/templates/_helpers.tpl": "{{- define \"a\" }}{{ end }}\n",
        "chart/templates/pdb.yaml": "{{- if .Values.pdb }}\napiVersion: {{ include \"v\" . }}\nkind: PodDisruptionBudget\n{{- end }}\n",
        "tpl/templates/mail.yaml": "subject: hi\n",
        "ku/kustomization.yaml": "resources: []\n",
        ".github/workflows/ci.yml": "on: push\njobs: {}\n", "compose.yaml": "services: {}\n",
    })
    def go(task, *paths):
        args = [x for q in paths for x in ("--path", q)]
        rc, e, err = cook_run("--project", str(p), *args, "--task", task, "--show-skills")
        sk = e.get("skills") or [] if e else []
        cleanup(e)
        return sk
    K, C = "standards/kubernetes/SKILL.md", "standards/cloudflare/SKILL.md"
    cy, unit = "standards/typescript/refs/cypress.md", "standards/typescript/refs/testing.md"
    runit, tc = "standards/react/refs/testing.md", "stacks/python/refs/typecheckers.md"
    mon = "standards/global/refs/monitoring.md"
    # Python checkers
    check("tl.1", "a mypy task loads the checker ref", tc in go("fix the mypy errors", "py/a.py"))
    check("tl.2", "an ordinary Python task does not", tc not in go("fix the bug", "py/a.py"))
    check("tl.3", "mypy.ini alone loads it", tc in go("tidy this", "py/mypy.ini"))
    # Cypress
    sk = go("write a Cypress login test", "web/cypress/e2e/login.cy.ts")
    check("tl.4", "a Cypress test loads the Cypress ref, not the Vitest one", cy in sk and unit not in sk, str(sk))
    for path in ("web/cypress/support/commands.js", "web/cypress.config.ts", "web/cypress/e2e/login.cy.ts"):
        sk = go("tidy this", path)
        check("tl.5", f"{path} alone loads the Cypress ref", cy in sk and unit not in sk, str(sk))
    sk = go("tidy this", "web/src/Button.cy.tsx")
    check("tl.6", "a component test loads react + Cypress, no Testing Library ref",
          cy in sk and "standards/react/SKILL.md" in sk and unit not in sk and runit not in sk, str(sk))
    sk = go("fix the tests", "web/cypress/e2e/login.cy.ts", "web/src/sum.test.ts")
    check("tl.7", "Cypress and Vitest files together load both refs", cy in sk and unit in sk, str(sk))
    sk = go("move this Cypress test to Vitest", "web/cypress/e2e/login.cy.ts")
    check("tl.8", "a move between runners loads both refs", cy in sk and unit in sk, str(sk))
    sk = go("fix the tests", "web/src/sum.test.ts")
    check("tl.9", "a Vitest file is unchanged", unit in sk and cy not in sk, str(sk))
    # Monitoring
    check("tl.10", "a Sentry task loads monitoring", mon in go("set up Sentry", "plain/index.ts"))
    check("tl.11", "'monitoring' alone does not", mon not in go("add a monitoring page", "plain/index.ts"))
    # Cloudflare
    for path in ("worker/src/index.ts", "new/src/index.ts", "worker/wrangler.jsonc"):
        check("tl.12", f"{path} loads Cloudflare", C in go("add a KV cache", path))
    for path in ("worker/src/App.tsx", "plain/index.ts"):
        check("tl.13", f"{path} does not", C not in go("add a cache", path))
    sk = go("add a migration", "d1/migrations/1.sql")
    check("tl.14", "a D1 migration gets the SQLite file, never PostgreSQL",
          "standards/database/refs/sqlite.md" in sk and "standards/database/refs/postgresql.md" not in sk, str(sk))
    check("tl.15", "a commented-out D1 binding is not evidence",
          cook_route.db_engines(p, ["worker/src/index.ts"], "tidy") != {"postgres"})
    check("tl.15b", "a D1 binding in cloudflare.config.ts counts too",
          cook_route.db_engines(p, ["new/src/index.ts"], "") == {"sqlite"})
    # Kubernetes
    for f in ("k/deploy.yaml", "k/second.yaml", "k/crlf.yaml", "k/crd.yml", "ku/kustomization.yaml", "chart/Chart.yaml",
              "chart/values.yaml", "chart/templates/_helpers.tpl", "chart/templates/pdb.yaml"):
        check("tl.16", f"{f} is Kubernetes", cook_route.touches_kubernetes(p, [f]))
    for f in ("k/split.yaml", "k/nested.yaml", "k/kubeconfig.yaml", "k/catalog-info.yaml", "k/skaffold.yaml", "k/cluster.yaml",
              "k/kind.yaml", "k/slo.yaml", "k/k3d.yaml", "k/kubelet.yaml", "tpl/templates/mail.yaml", ".github/workflows/ci.yml", "compose.yaml",
              "k/missing.yaml", "../outside.yaml"):
        check("tl.17", f"{f} is not", not cook_route.touches_kubernetes(p, [f]))
    sk = go("harden this", "k/deploy.yaml")
    helm = "standards/kubernetes/refs/helm-kustomize.md"
    check("tl.18", "a plain manifest loads the shelf without the Helm ref", K in sk and helm not in sk, str(sk))
    check("tl.19", "a chart loads the Helm ref too", {K, helm} <= set(go("harden this", "chart/values.yaml")))
    check("tl.20", "'harden a Kubernetes deployment' routes with no file", "kubernetes" in classify_tags("harden a Kubernetes deployment"))
    # everyday words route neither shelf
    for prose in ("move parsing to a web worker", "add a service class", "write a deployment script", "store it as a KV pair",
                  "add an ingress check to the pod service", "point Cloudflare DNS at the server"):
        tags = classify_tags(prose)
        check("tl.21", f"no new shelf from: {prose}", not {"cloudflare", "kubernetes", "monitoring"} & set(tags), str(tags))
    # touched YAML never crowds source files out of the content scan, nor changes other keys
    many = {f"y/{i:03}.yaml": "a: 1\n" for i in range(210)}
    many["w.ts"] = 'import { vi } from "vitest"\n'
    q = mk_project(many)
    check("tl.22", "210 YAML files leave the .ts scan alone", "w.ts" in cook_route.scan_contents(q, sorted(many)))
    sig = cook_cache.gather(["compose.yaml"], p)
    check("tl.23", "an ordinary YAML file adds no hint", sig["domain_hints"] == [] and not sig["content_hits"], str(sig))
    shutil.rmtree(q, ignore_errors=True)
    shutil.rmtree(p, ignore_errors=True)
    reset_cache()


def test_v1140_apps() -> None:
    """v1.14.0: Vue, Electron and Tauri are recognised per file, and keep React out."""
    reset_cache()
    pkg = lambda *d: json.dumps({"dependencies": {(x + "@").split("@")[0] or x: "^3.5.0" for x in d}})  # noqa: E731
    vue2 = json.dumps({"dependencies": {"vue": "^2.7.0"}})
    el = json.dumps({"dependencies": {"react": "^19"}, "devDependencies": {"electron": "^43", "vite": "^8"}})
    p = mk_project({
        "v/package.json": pkg("vue", "vite"), "v/tsconfig.json": "{}",
        "v/src/App.vue": '<script setup lang="ts">\nconst a = 1\n</script>\n', "v/src/Js.vue": "<script setup>\n</script>\n",
        "v/src/stores/cart.ts": "import { defineStore } from 'pinia'\n", "v/src/pages/api.ts": "export const a = 1\n",
        "v/src/Row.tsx": "export default () => null\n", "v/src/util.ts": "export const a = 1\n",
        "v/tests/App.spec.ts": "import { mount } from '@vue/test-utils'\nimport { it } from 'vitest'\n",
        "two/package.json": vue2, "two/src/App.vue": "<script>\n</script>\n",
        "both/package.json": pkg("vue", "react"), "both/src/A.tsx": "export {}\n", "both/src/B.vue": "<template/>\n",
        "r/package.json": pkg("react", "vite"), "r/src/A.tsx": "import React from 'react'\n", "r/src/main.ts": "x\n",
        "r/src/main/index.ts": "x\n",
        "e/package.json": el, "e/src/main/index.ts": "import { app } from 'electron'\n",
        "e/src/main/files.ts": "export const read = 1\n", "e/src/preload/index.ts": "const { contextBridge } = require('electron')\n",
        "e/src/renderer/src/App.tsx": "export const A = () => null\n", "e/src/renderer/main/x.ts": "x\n",
        "e/electron-builder.yml": "appId: a\n", "e/src/browser.ts": "import x from 'electron-to-chromium'\n",
        "chrom/package.json": json.dumps({"devDependencies": {"electron-to-chromium": "1"}}), "chrom/main/a.ts": "x\n",
        "t/package.json": pkg("react"), "t/tsconfig.json": "{}", "t/src/App.tsx": "export const A = () => null\n",
        "t/src-tauri/tauri.conf.json": "{}", "t/src-tauri/Cargo.toml": "[dependencies]\ntauri = \"2\"\n",
        "t/src-tauri/src/lib.rs": "fn a() {}\n", "t/src-tauri/capabilities/main.json": "{}",
        "t/crates/core/Cargo.toml": "[dependencies]\nserde = \"1\"\n", "t/crates/core/lib.rs": "x\n",
    })
    def go(task, *paths, project="."):
        args = [x for q in paths for x in ("--path", q)]
        rc, e, err = cook_run("--project", str(p / project), *args, "--task", task, "--show-skills")
        sk = e.get("skills") or [] if e else []
        cleanup(e)
        return sk
    def shelves(sk):
        return {s.split("/")[1] for s in sk} - {"global"}
    V, E, T = "standards/vue/SKILL.md", "standards/electron/SKILL.md", "standards/tauri/SKILL.md"
    for n, (project, task, paths, want) in enumerate((
            ("v", "add typed props to this component", ["src/App.vue"], {"vue", "typescript"}),
            ("v", "tidy the vite build and props", ["src/App.vue"], {"vue", "typescript"}),
            ("v", "tidy this", ["src/stores/cart.ts"], {"vue", "typescript"}),
            ("v", "tidy this", ["src/pages/api.ts"], {"typescript"}),
            ("v", "tidy this", ["src/Row.tsx"], {"vue", "typescript"}),
            ("v", "port this React component", ["src/App.vue"], {"vue", "typescript", "react"}),
            ("both", "tidy this", ["src/A.tsx"], {"react", "typescript"}),
            ("both", "tidy this", ["src/B.vue"], {"vue", "react"}),
            ("r", "add typed props", ["src/A.tsx"], {"react", "typescript"}),
            ("r", "tidy this", ["src/main/index.ts"], {"react", "typescript"}),
            ("e", "add an IPC handler that saves a file", ["src/main/index.ts"], {"electron", "typescript"}),
            ("e", "tidy this", ["src/main/files.ts"], {"electron", "typescript"}),
            ("e", "tidy this", ["src/preload/index.ts"], {"electron", "typescript"}),
            ("e", "tidy this", ["src/renderer/src/App.tsx"], {"react", "typescript"}),
            ("e", "tidy this", ["src/main/index.ts", "src/renderer/src/App.tsx"], {"electron", "react", "typescript"}),
            ("e", "sign the build", ["electron-builder.yml"], {"electron"}),
            ("t", "add a command that reads a file", ["src-tauri/src/lib.rs"], {"tauri", "rust"}),
            ("t", "tidy this", ["src-tauri/capabilities/main.json"], {"tauri"}),
            ("t", "tidy this", ["src/App.tsx"], {"react", "typescript"}),
            ("t", "tidy this", ["src/App.tsx", "src-tauri/src/lib.rs"], {"react", "tauri", "typescript", "rust"})), 1):
        sk = go(task, *paths, project=project)
        check(f"ap.{n}", f"{project}: {task} {paths} loads {sorted(want)}", shelves(sk) == want, str(sk))
    for f, el_, ta, vu in (("e/src/renderer/main/x.ts", 0, 0, 0), ("e/src/browser.ts", 0, 0, 0), ("chrom/main/a.ts", 0, 0, 0),
                           ("t/crates/core/lib.rs", 0, 0, 0), ("t/src-tauri/Cargo.toml", 0, 1, 0), ("two/src/App.vue", 0, 0, 0),
                           ("v/src/Js.vue", 0, 0, 1), ("v/src/util.ts", 0, 0, 0), ("../out/App.rs", 0, 0, 0)):
        got = (cook_route.is_electron_file(p, f), cook_route.is_tauri_file(p, f), cook_route.is_vue_file(p, f))
        check("ap.30", f"{f} is {(el_, ta, vu)}", got == (bool(el_), bool(ta), bool(vu)), str(got))
    # layouts seen in real apps: the dependency only in the root package, a crate outside src-tauri
    q = mk_project({"package.json": json.dumps({"devDependencies": {"electron": "45"}}),
                    "app/package.json": json.dumps({"dependencies": {"react": "19"}}),
                    "app/src/main-process/menu.ts": "export const a = 1\n", "app/src/ui/app.tsx": "x\n",
                    "crates/app-tauri/tauri.conf.json": "{}", "crates/app-tauri/tauri.conf.nightly.json": "{}",
                    "crates/app-tauri/src/menu.rs": "x\n"})
    check("ap.37", "Electron dependency in the root package", cook_route.is_electron_file(q, "app/src/main-process/menu.ts")
          and not cook_route.is_electron_file(q, "app/src/ui/app.tsx"))
    check("ap.38", "a Tauri crate outside src-tauri", all(cook_route.is_tauri_file(q, f"crates/app-tauri/{x}")
                                                          for x in ("src/menu.rs", "tauri.conf.nightly.json")))
    shutil.rmtree(q, ignore_errors=True)
    sig = cook_cache.gather(["src/App.vue"], p / "two")
    cl = cook_cache.do_classify("fix the v-model", sig, ["vue"])
    check("ap.31", "a Vue 2 project never gets the Vue 3 shelf", "domain:vue" not in cl["routes"], str(cl))
    check("ap.32", "ordinary signals carry no skip list", "skip_tags" not in cook_cache.gather(["src/A.tsx"], p / "r"))
    sk = go("add a store for the cart", "src/stores/cart.ts", project="v")
    check("ap.33", "a Pinia store loads the state ref", "standards/vue/refs/state-and-routing.md" in sk, str(sk))
    sk = go("fix this test", "tests/App.spec.ts", project="v")
    check("ap.34", "a component test loads the tooling ref, no React Testing Library ref",
          "standards/vue/refs/tooling.md" in sk and "standards/react/refs/testing.md" not in sk, str(sk))
    for prose, tag in (("fix the Vue component", "vue"), ("our Electron app", "electron"), ("a Tauri command", "tauri")):
        check("ap.35", f"'{prose}' routes without a file", tag in classify_tags(prose))
    for prose in ("watch the store and setup a ref", "open the main window and preload data", "run the command with this capability",
                  "add a computed column", "use an SFC-like layout"):
        tags = classify_tags(prose)
        check("ap.36", f"no new shelf from: {prose}", not {"vue", "electron", "tauri"} & set(tags), str(tags))
    shutil.rmtree(p, ignore_errors=True)
    reset_cache()


def test_v1153_real_layouts() -> None:
    """v1.15.3: layouts from a trial on ten real projects, copied without their code."""
    reset_cache()
    pkg = lambda **d: json.dumps({"dependencies": d})  # noqa: E731
    p = mk_project({
        # a Rust workspace beside a React UI, and a UI in a folder called tauri
        "rs/package.json": pkg(react="19"), "rs/tsconfig.json": "{}",
        "rs/crates/core/Cargo.toml": "[dependencies]\nserde = \"1\"\n", "rs/crates/core/src/lib.rs": "x\n",
        "rs/api/main.go": "package main\n", "rs/src/pages/home.tsx": "export {}\n",
        "rs/apps/tauri/package.json": pkg(react="19"), "rs/apps/tauri/src/App.tsx": "export {}\n",
        "rs/apps/tauri/src-tauri/tauri.conf.json": "{}", "rs/apps/tauri/src-tauri/src/main.rs": "x\n",
        # an Electron app in packages/app, no Next.js
        "ef/package.json": "{}", "ef/tsconfig.json": "{}",
        "ef/packages/app/package.json": pkg(electron="45", react="19"),
        "ef/packages/app/src/gist.ts": "export {}\n", "ef/packages/app/src/ui/Shell.tsx": "export {}\n",
        "ef/packages/app/src/privacy.main.ts": "export {}\n", "ef/packages/app/src/state/app.preload.ts": "export {}\n",
        # Next.js in one package of a monorepo, and no package.json at all
        "nx/package.json": "{}", "nx/apps/site/package.json": pkg(next="16", react="19"),
        "nx/apps/site/app/page.tsx": "export {}\n", "bare/app/page.tsx": "export {}\n",
        # Electron with a Solid UI that borrows Electron's types
        "so/package.json": json.dumps({"dependencies": {"solid-js": "1"}, "devDependencies": {"electron": "45"}}),
        "so/tsconfig.json": "{}",
        "so/src/ui/Title.tsx": "import { type Menu, type MenuItem } from 'electron';\n",
        "so/src/ui/Bar.tsx": "import type { Menu } from 'electron'\n",
        "so/src/ui/Both.tsx": "import { type Menu, shell } from 'electron'\n",
        "so/src/tools.ts": "import type { MenuItem } from 'electron'\n",
    })
    for n, (project, task, paths, want) in enumerate((
            ("rs", "tidy this", ["crates/core/src/lib.rs"], {"rust"}),
            ("rs", "tidy this", ["crates/core/Cargo.toml"], {"rust"}),
            ("rs", "tidy this", ["api/main.go"], {"go"}),
            ("rs", "tidy this", ["crates/core/src/lib.rs", "src/pages/home.tsx"], {"react", "typescript", "rust"}),
            ("rs", "match the TypeScript types", ["crates/core/src/lib.rs"], {"typescript", "rust"}),
            ("rs", "tidy this", ["src/pages/home.tsx"], {"react", "typescript"}),
            ("rs", "move this page to Next.js", ["src/pages/home.tsx"], {"nextjs", "react", "typescript"}),
            ("rs", "tidy this", ["apps/tauri/src/App.tsx"], {"react", "typescript"}),
            ("rs", "call the Tauri command", ["apps/tauri/src/App.tsx"], {"react", "tauri", "typescript"}),
            ("rs", "tidy this", ["apps/tauri/src-tauri/src/main.rs"], {"tauri", "rust"}),
            ("ef", "tidy this", ["packages/app/src/gist.ts"], {"typescript"}),
            ("ef", "tidy this", ["packages/app/src/ui/Shell.tsx"], {"react", "typescript"}),
            ("ef", "tidy this", ["packages/app/src/privacy.main.ts"], {"electron", "typescript"}),
            ("ef", "tidy this", ["packages/app/src/state/app.preload.ts"], {"typescript"}),
            ("nx", "tidy this", ["apps/site/app/page.tsx"], {"nextjs", "typescript"}),
            ("bare", "tidy this", ["app/page.tsx"], {"nextjs", "typescript"}),
            ("so", "tidy this", ["src/ui/Title.tsx"], {"typescript"}),
            ("so", "tidy this", ["src/ui/Bar.tsx"], {"typescript"}),
            ("so", "tidy this", ["src/ui/Both.tsx"], {"electron", "typescript"}),
            ("so", "tidy this", ["src/tools.ts"], {"electron", "typescript"})), 1):
        args = [x for q in paths for x in ("--path", q)]
        rc, e, err = cook_run("--project", str(p / project), *args, "--task", task, "--show-skills")
        sk = e.get("skills") or [] if e else []
        cleanup(e)
        got = {s.split("/")[1] for s in sk} - {"global"}
        check(f"rl.{n}", f"{project}: {task} {paths} loads {sorted(want)}", got == want, str(sorted(got)))
    shutil.rmtree(p, ignore_errors=True)
    reset_cache()


def test_v1150_flags_tracking() -> None:
    """v1.15.0: feature flags and event tracking, by phrase and by SDK in a touched file."""
    reset_cache()
    F, T = "feature-flags", "event-tracking"
    cases = {
        "a.tsx": ("import { useFlags } from 'launchdarkly-react-client-sdk'\n", {F}),
        "b.ts": ("import {\n  flag,\n} from 'flags/next'\n", {F}),
        "c.ts": ("const { OpenFeature } = require('@openfeature/server-sdk')\n", {F}),
        "d.py": ("from UnleashClient import UnleashClient\n", {F}),
        "e.py": ("import ldclient\nfrom ldclient.config import Config\n", {F}),
        "f.go": ('import (\n\t"fmt"\n\tld "github.com/launchdarkly/go-server-sdk/v7"\n)\n', {F}),
        "g.dart": ("import 'package:firebase_remote_config/firebase_remote_config.dart';\n", {F}),
        "h.swift": ("import Foundation\nimport FirebaseRemoteConfig\n", {F}),
        "i.ts": ("import { Experiment } from '@amplitude/experiment-js-client'\n", {F}),
        "j.vue": ("<script setup>\nconst on = useFeatureFlag('x')\n</script>\n", {F}),
        "k.ts": ("import posthog from 'posthog-js'\nif (posthog.isFeatureEnabled('x')) {}\n", {F, T}),
        "l.ts": ("import * as amplitude from '@amplitude/analytics-browser'\n", {T}),
        "m.py": ("import posthog\n", {T}),
        "n.py": ("from mixpanel import Mixpanel\n", {T}),
        "o.tsx": ("window.gtag('event', 'x')\n", {T}),
        "p.swift": ("import PostHog\n", {T}),
        "q.go": ('import "github.com/segmentio/analytics-go/v3"\n', {T}),
        "r.dart": ("import 'package:firebase_analytics/firebase_analytics.dart';\n", {T}),
        "s.ts": ("analytics.track('Order Completed', { total })\n", {T}),
        "t.swift": ("import AmplitudeSwift\n", {T}),
        "u.go": ('import "github.com/open-feature/go-sdk/openfeature"\n', {F}),
        # nothing here is a flag provider or an analytics SDK
        "v.ts": ("import amplitude from './audio/amplitude'\nimport { flags } from './cli'\n", set()),
        "w.py": ("import argparse\nflags = parser.parse_args()\n", set()),
        "x.go": ('import "flag"\nvar v = flag.Bool("v", false, "")\n', set()),
        "y.tsx": ("<button onClick={(event) => track(event)} />\nimport { Track } from './track'\n", set()),
        "z.py": ("def amplitude(signal): return max(signal)\n", set()),
        "package.json": ('{"dependencies": {"posthog-js": "1", "statsig-js": "1"}}', set()),
    }
    p = mk_project({k: v[0] for k, v in cases.items()})
    for f, (_text, want) in cases.items():
        got = set(cook_route.sdk_concerns(p, [f]))
        check("ft.1", f"{f} signals {sorted(want)}", got == want, str(got))
    check("ft.2", "a file outside the project is never read", cook_route.sdk_concerns(p / "sub", ["../a.tsx"]) == [])
    sig = cook_cache.gather(["y.tsx"], p)
    check("ft.3", "an ordinary file keeps its concern hints empty", sig["concern_hints"] == [], str(sig))

    def go(task, *paths):
        args = [x for q in paths for x in ("--path", q)]
        rc, e, err = cook_run("--project", str(p), *args, "--task", task, "--show-skills")
        sk = e.get("skills") or [] if e else []
        cleanup(e)
        return sk
    ff, et = (f"standards/global/refs/{c}.md" for c in (F, T))
    sk = go("tidy this", "k.ts")
    check("ft.4", "a file using PostHog for both loads both refs", {ff, et} <= set(sk), str(sk))
    sk = go("tidy this", "l.ts")
    check("ft.5", "an analytics file loads tracking only", et in sk and ff not in sk, str(sk))
    sk = go("tidy this", "y.tsx")
    check("ft.6", "an ordinary file loads neither", not {ff, et} & set(sk), str(sk))
    for flag, ref in ((F, ff), (T, et)):
        rc, e, err = cook_run("--project", str(p), "--flag", flag, "--show-skills")
        check("ft.7", f"--{flag} loads only its ref", rc == 0 and e["skills"] == [ref], err)
        cleanup(e)
    for prose, want in (
            ("put the new checkout behind a feature flag", {F}), ("add a kill switch for payments", {F}),
            ("run an A/B test on the pricing page", {F}), ("read the LaunchDarkly value on the server", {F}),
            ("add event tracking to signup", {T}), ("add a cookie banner", {T}), ("send a GA4 purchase event", {T}),
            ("set up PostHog", {T}), ("add analytics to the checkout page", {T}),
            ("track the exposure event for the experiment variant", {F})):
        got = {F, T} & set(classify_tags(prose))
        check("ft.8", f"'{prose}' routes to {sorted(want)}", got == want, str(got))
    for prose in ("add a --verbose flag to the CLI", "parse command line flags", "set the compiler flag", "fix the click event handler",
                  "build the analytics dashboard", "handle keyboard events", "audio amplitude meter", "swipe the Flutter PageView",
                  "set the git remote config", "set up error tracking", "experiment with a new layout", "add a toggle button",
                  "do a gradual rollout of the deployment", "track the scroll position", "split tests across CI shards"):
        got = {F, T} & set(classify_tags(prose))
        check("ft.9", f"neither from: {prose}", not got, str(got))
    shutil.rmtree(p, ignore_errors=True)
    reset_cache()


def test_v1160_api_rules() -> None:
    """v1.16.0: API design, integrations and the framework guide, by wording, file name and import."""
    reset_cache()
    D, I, N = "api-design", "integrations", "nodejs"
    for prose, want in (
            ("Add a webhook handler for Stripe events", {I}), ("Make order creation idempotent", {D}),
            ("Add rate limiting to the public routes", {D}), ("Add a POST /orders handler", {D}),
            ("Add a controller that returns the user's invoices", {D}), ("Add a swagger doc", {D}),
            ("Deprecate the v1 routes", {D}), ("Stream progress with server-sent events", {D}),
            ("Add a tRPC router for users", {N}), ("Add a POST /orders handler in Express with TypeScript", {D, N, "typescript"}),
            ("Add a Stripe webhook in TypeScript", {I, "typescript"}), ("Call the Shopify API and retry on failure", {D, I})):
        got = set(classify_tags(prose))
        check("api.1", f"'{prose}' routes to {sorted(want)}", got == want, str(sorted(got)))
    for prose in ("rename the React Router route", "add a Flutter TextEditingController", "retry the failed test",
                  "stream a file to disk", "express the date in UTC", "make the migration script idempotent",
                  "add an express checkout button", "add a route to the settings page", "the view controller leaks",
                  "retry the flaky CI job", "post the summary to the user", "a controller for the animation"):
        got = {D, I, N} & set(classify_tags(prose))
        check("api.2", f"no API rules from: {prose}", not got, str(got))
    exp, plain = json.dumps({"dependencies": {"express": "5"}}), "export {}\n"
    p = mk_project({
        "e/package.json": exp, "e/src/routes/orders.ts": "import { Router } from 'express'\n",
        "e/src/routes/users.ts": plain, "e/src/webhooks/stripe.ts": plain, "e/openapi.yaml": "openapi: 3.1.0\n",
        "e/src/hooks.ts": "stripe.webhooks.constructEvent(raw, sig, key)\n", "e/src/util.ts": plain,
        "e/lib/old.js": "const express = require('express')\n", "e/docs/webhooks.md": "x\n",
        "w/package.json": json.dumps({"dependencies": {"react": "19"}}), "w/src/routes/home.ts": plain,
        "w/src/webhook-list.tsx": plain, "w/src/expression.ts": "const kind = expression('express-ish')\n",
        "h/package.json": json.dumps({"dependencies": {"hono": "5"}}), "h/wrangler.jsonc": '{"main": "src/index.ts"}',
        "h/src/index.ts": "import { Hono } from 'hono'\n",
        # the client side of tRPC: the guide without the Node.js rules
        "t/package.json": json.dumps({"dependencies": {"react": "19", "@trpc/client": "11"}}),
        "t/src/client.ts": "import { createTRPCClient } from '@trpc/client'\n",
        "n/package.json": json.dumps({"dependencies": {"@nestjs/core": "12"}}),
        "n/src/cats.controller.ts": "import { Controller } from '@nestjs/common'\n",
    })
    # A server framework in package.json already loaded nodejs before v1.16.0, for any file.
    ref = {D: "standards/global/refs/api-design.md", I: "standards/global/refs/integrations.md",
           N: "standards/nodejs/SKILL.md", "guide": "standards/nodejs/refs/api.md"}
    for n, (project, f, want) in enumerate((
            ("e", "src/routes/orders.ts", {D, N, "guide"}), ("e", "src/routes/users.ts", {D, N}),
            ("e", "src/webhooks/stripe.ts", {I, N}), ("e", "openapi.yaml", {D, N}), ("e", "src/hooks.ts", {I, N}),
            ("e", "src/util.ts", {N}), ("e", "lib/old.js", {N, "guide"}), ("e", "docs/webhooks.md", {N}),
            ("w", "src/routes/home.ts", set()), ("w", "src/webhook-list.tsx", set()), ("w", "src/expression.ts", set()),
            ("h", "src/index.ts", {"guide", N}), ("t", "src/client.ts", {"guide"}), ("n", "src/cats.controller.ts", {D, N, "guide"})), 1):
        rc, e, err = cook_run("--project", str(p / project), "--path", f, "--task", "tidy this", "--show-skills")
        sk = set(e.get("skills") or []) if e else set()
        cleanup(e)
        got = {k for k, v in ref.items() if v in sk}
        check(f"api.3.{n}", f"{project}/{f} loads {sorted(want)}", got == want, str(sorted(got)) + err)
    rc, e, err = cook_run("--project", str(p), "--flag", I, "--show-skills")
    check("api.4", "--integrations loads only its ref", rc == 0 and e["skills"] == [ref[I]], err)
    cleanup(e)
    shutil.rmtree(p, ignore_errors=True)
    reset_cache()


def main() -> int:
    digest0 = tree_digest()
    STATE.mkdir(exist_ok=True)
    tmp = Path(tempfile.mkdtemp())
    backup = tmp / "routing.json.bak"
    had = ROUTING.exists()
    if had:
        shutil.copy(ROUTING, backup)
    ROUTING.write_text(json.dumps({"version": 1, "entries": {}}))
    existing = {p.name for p in STATE.iterdir()}
    try:
        for fn in (lambda: test_fixtures(tmp), lambda: test_needs_llm(tmp), test_prose,
                   lambda: test_telemetry(tmp), test_errors, test_explain, test_raw_args,
                   test_bare_flags, test_bare_cache, test_p5_expected,
                   test_p5b_aliases, test_p5b_structural, test_p5b_inline_test,
                   test_p5b_explain_reasons, test_p5b_fixtures,
                   lambda: test_slice(tmp), lambda: test_consumer(tmp), test_core,
                   test_v160_loading, test_v1120_python, test_go_rules, test_bash_rules, test_rust_rules, test_kotlin_rules, test_android_rules, test_v1122_engine,
                   test_v1130_tooling, test_v1140_apps, test_v1150_flags_tracking, test_v1160_api_rules,
                   test_v1153_real_layouts):
            fn()
    finally:
        for p in STATE.iterdir():
            if p.name not in existing:
                p.unlink(missing_ok=True)
        if had:
            shutil.copy(backup, ROUTING)
        else:
            ROUTING.unlink(missing_ok=True)
    if had:
        import filecmp
        check("R.1", "routing.json restored byte-identical", filecmp.cmp(backup, ROUTING, shallow=False))
    shutil.rmtree(tmp, ignore_errors=True)
    check("R.2", "no standards or vocab file modified by the run", tree_digest() == digest0)
    failed = [r for r in results if not r[1]]
    print(f"\n{len(results) - len(failed)}/{len(results)} passed")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
