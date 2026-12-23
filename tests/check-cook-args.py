#!/usr/bin/env python3
"""D1–D7 acceptance tests for cook-feat-args (cook_cache.py --flag / --prose support).

Exercises scripts/cook_cache.py directly against the criteria in
improve/robust/cook-feat-args-acceptance.md §D. Exits 0 on all-pass,
non-zero on any failure. Routing.json is backed up and restored so real
cache state is never disturbed.
"""
import fcntl
import importlib.util
import json
import os
import subprocess
import sys
import tempfile
import uuid
from pathlib import Path
from typing import List, Optional

COOK_ROOT = Path(__file__).resolve().parents[1]
SCRIPT = COOK_ROOT / "scripts" / "cook_cache.py"
VOCAB = COOK_ROOT / "vocab" / "tag-vocabulary.json"
ROUTING = COOK_ROOT / ".agent-skills" / "routing.json"

results: List[tuple] = []

# L7a (v1.9.0): D6/D7 used to key their cache entries on an empty temp project
# plus a flag, so every run produced the SAME fingerprint in the SHARED
# .agent-skills/routing.json. When runs overlapped (this script, test_cook_run.py
# and test_payload_cache.py all back up / restore that file), one run's backup
# captured another run's test entry and its restore made it permanent; the
# entry stays "fresh" until the vocab file changes, so D6.1 read "hit" on every
# run until then. Each run now adds one explicit path unique to the run, which
# gives a fingerprint no other run (or real use) can produce, and tags its
# entries so they are pruned after the restore.
RUN_TAG = f"check-cook-args-{uuid.uuid4().hex[:12]}"
RUN_PATH = f"{RUN_TAG}.txt"
TEST_INTENT = "check-cook-args"
# Overlapping runs of this script are serialised: cook_cache.py's own write is
# not safe for concurrent writers (shared .json.tmp name, read-modify-write).
# Other verify scripts that touch routing.json may take the same lock.
TEST_LOCK = Path(tempfile.gettempdir()) / "cook-routing-tests.lock"


def check(cid: str, desc: str, ok: bool, detail: str = "") -> None:
    results.append((cid, ok, desc))
    status = "PASS" if ok else "FAIL"
    suffix = f"  — {detail}" if detail and not ok else ""
    print(f"  {status}  {cid}  {desc}{suffix}")


def run_cache(*args: str, expect_fail: bool = False):
    """Run cook_cache.py; return (returncode, stdout, stderr)."""
    cmd = [sys.executable, str(SCRIPT), *args]
    r = subprocess.run(cmd, capture_output=True, text=True)
    return r.returncode, r.stdout, r.stderr


def lookup(*extra: str, project: Optional[Path] = None):
    """Run cook_cache.py lookup and return the parsed JSON blob."""
    args = ["lookup"]
    if project:
        args += ["--project", str(project)]
    args += list(extra)
    rc, out, err = run_cache(*args)
    if rc != 0:
        raise RuntimeError(f"lookup failed: {err.strip()}")
    return json.loads(out)


def write(fp: str, skills: str, flags: Optional[List[str]] = None, mode: Optional[str] = None,
          intent: str = TEST_INTENT) -> None:
    args = ["write", "--fingerprint", fp, "--intent", intent, "--skills", skills]
    for f in (flags or []):
        args += ["--flag", f]
    if mode:
        args += ["--mode", mode]
    rc, _, err = run_cache(*args)
    if rc != 0:
        raise RuntimeError(f"write failed: {err.strip()}")


def _load_module():
    """Import cook_cache as a module (for direct function testing)."""
    spec = importlib.util.spec_from_file_location("cook_cache", SCRIPT)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


# ──────────────────────────────────────────────────────────────────────────────

def test_d1():
    """D1 — Flag namespace closure: resolver flag set == vocab routes_to set."""
    print("D1 — Flag namespace closure")
    vocab = json.loads(VOCAB.read_text())
    expected: set[str] = set()
    for tag_data in vocab["tags"].values():
        for target in tag_data.get("routes_to", []):
            parts = target.split(":", 1)
            if len(parts) == 2:
                expected.add(parts[1])

    mod = _load_module()
    got = mod.valid_flags()

    check("D1.1", "resolver valid_flags() == vocab routes_to set",
          got == expected,
          f"missing={sorted(expected - got)} extra={sorted(got - expected)}")


def test_d2():
    """D2 — Fingerprint stability (backwards-compat + flag isolation)."""
    print("D2 — Fingerprint stability")
    mod = _load_module()

    signals = {
        "files": [], "frameworks": [], "domain_hints": [], "concern_hints": [],
    }

    fp_none = mod.fingerprint(signals, flags=None)
    fp_empty = mod.fingerprint(signals, flags=[])
    fp_bare = mod.fingerprint(signals)

    check("D2.1", "no-flags fingerprint identical whether flags=None, [], or omitted",
          fp_none == fp_empty == fp_bare,
          f"none={fp_none!r} empty={fp_empty!r} bare={fp_bare!r}")

    fp_sec = mod.fingerprint(signals, flags=["security"])
    fp_react = mod.fingerprint(signals, flags=["react"])

    check("D2.2", "(no flags), (security), (react) all produce distinct fingerprints",
          len({fp_bare, fp_sec, fp_react}) == 3,
          f"auto={fp_bare!r} security={fp_sec!r} react={fp_react!r}")

    fp_sec2 = mod.fingerprint(signals, flags=["security"])
    check("D2.3", "same flags on same signals → same fingerprint (deterministic)",
          fp_sec == fp_sec2,
          f"{fp_sec!r} != {fp_sec2!r}")

    fp_rn = mod.fingerprint(signals, flags=["react", "nextjs"])
    fp_nr = mod.fingerprint(signals, flags=["nextjs", "react"])
    check("D2.4", "flag order is irrelevant (fingerprint normalises via sort)",
          fp_rn == fp_nr,
          f"{fp_rn!r} != {fp_nr!r}")

    # Backwards-compat: the no-flags basis must not contain a "flags" key
    import hashlib
    old_basis = json.dumps({
        "files": signals["files"],
        "frameworks": signals["frameworks"],
        "domain_hints": signals["domain_hints"],
        "concern_hints": signals["concern_hints"],
    }, sort_keys=True)
    old_fp = hashlib.sha256(old_basis.encode()).hexdigest()[:16]
    check("D2.5", "no-flags fingerprint matches pre-feature signals-only basis (B2 compat)",
          fp_bare == old_fp,
          f"got={fp_bare!r} expected={old_fp!r}")


def test_d3():
    """D3 — Explicit mode suppresses fallback; auto mode retains it on empty surface."""
    print("D3 — Explicit mode suppresses fallback")
    with tempfile.TemporaryDirectory() as tmp:
        project = Path(tmp)  # empty dir: no git, no manifests → fallback: true on auto

        blob_auto = lookup("--project", str(project))
        check("D3.1", "auto mode on empty surface → fallback: true",
              blob_auto.get("fallback") is True,
              f"got fallback={blob_auto.get('fallback')!r}")

        blob_flags = lookup("--flag", "security", "--project", str(project))
        check("D3.2", "explicit-flags on empty surface → fallback: false",
              blob_flags.get("fallback") is False,
              f"got fallback={blob_flags.get('fallback')!r}")
        check("D3.3", "explicit-flags output has mode: explicit-flags",
              blob_flags.get("mode") == "explicit-flags",
              f"got mode={blob_flags.get('mode')!r}")

        blob_prose = lookup("--prose", "refactor oauth", "--project", str(project))
        check("D3.4", "explicit-prose on empty surface → fallback: false",
              blob_prose.get("fallback") is False,
              f"got fallback={blob_prose.get('fallback')!r}")


def test_d4():
    """D4 — Prose skips cache (status: skip, no writes to routing.json)."""
    print("D4 — Prose skips cache")
    with tempfile.TemporaryDirectory() as tmp:
        project = Path(tmp)
        pre_mtime = ROUTING.stat().st_mtime if ROUTING.exists() else None

        blob1 = lookup("--prose", "oauth callback", "--project", str(project))
        check("D4.1", "prose-only → status: skip",
              blob1.get("status") == "skip",
              f"got {blob1.get('status')!r}")
        check("D4.2", "prose-only → mode: explicit-prose",
              blob1.get("mode") == "explicit-prose",
              f"got {blob1.get('mode')!r}")

        post_mtime = ROUTING.stat().st_mtime if ROUTING.exists() else None
        check("D4.3", "routing.json not modified by prose lookup",
              pre_mtime == post_mtime)

        blob2 = lookup("--flag", "react", "--prose", "fix renders", "--project", str(project))
        check("D4.4", "flag + prose → status: skip, mode: explicit-prose",
              blob2.get("status") == "skip" and blob2.get("mode") == "explicit-prose",
              f"status={blob2.get('status')!r} mode={blob2.get('mode')!r}")

        blob3 = lookup("--prose", "completely different wording", "--project", str(project))
        check("D4.5", "different prose wording also returns skip (no collision)",
              blob3.get("status") == "skip")


def test_d5():
    """D5 — Unknown flag → non-zero exit with usage naming the flag."""
    print("D5 — Unknown flag error")
    with tempfile.TemporaryDirectory() as tmp:
        rc, out, err = run_cache("lookup", "--project", tmp, "--flag", "notarealflag")
        check("D5.1", "unknown flag → non-zero exit",
              rc != 0,
              f"exited {rc}")
        check("D5.2", "stderr names the unknown flag",
              "notarealflag" in err,
              f"stderr={err!r}")
        check("D5.3", "stderr lists valid flags",
              "security" in err and "react" in err,
              f"stderr={err!r}")


def test_d6():
    """D6 — Cache round-trip: lookup → write → lookup returns status: hit."""
    print("D6 — Cache round-trip (flag-only)")
    with tempfile.TemporaryDirectory() as tmp:
        project = Path(tmp)

        # Initial lookup (miss expected — fresh cache)
        blob_miss = lookup("--flag", "security", "--path", RUN_PATH, "--project", str(project))
        check("D6.1", "first lookup on fresh cache → miss or stale",
              blob_miss.get("status") in ("miss", "stale"),
              f"got {blob_miss.get('status')!r}")

        fp = blob_miss["fingerprint"]
        skills = "standards/global/refs/security.md"
        write(fp, skills, flags=["security"], mode="explicit-flags")

        blob_hit = lookup("--flag", "security", "--path", RUN_PATH, "--project", str(project))
        check("D6.2", "second lookup → status: hit",
              blob_hit.get("status") == "hit",
              f"got {blob_hit.get('status')!r}")
        check("D6.3", "hit replays routing.skills",
              blob_hit.get("routing", {}) and
              skills in blob_hit["routing"].get("skills", []),
              f"routing={blob_hit.get('routing')!r}")


def test_d7():
    """D7 — Two-domain flag composition: both shelves appear in routing.skills."""
    print("D7 — Two-domain flag composition")
    with tempfile.TemporaryDirectory() as tmp:
        project = Path(tmp)

        blob_miss = lookup("--flag", "react", "--flag", "nextjs", "--path", RUN_PATH, "--project", str(project))
        fp = blob_miss["fingerprint"]

        skills = (
            "standards/react/SKILL.md,"
            "standards/react/refs/component-patterns.md,"
            "standards/nextjs/SKILL.md,"
            "standards/nextjs/refs/app-router.md"
        )
        write(fp, skills, flags=["react", "nextjs"], mode="explicit-flags")

        blob_hit = lookup("--flag", "react", "--flag", "nextjs", "--path", RUN_PATH, "--project", str(project))
        check("D7.1", "two-domain lookup → status: hit",
              blob_hit.get("status") == "hit",
              f"got {blob_hit.get('status')!r}")

        recorded_skills = blob_hit.get("routing", {}).get("skills", [])
        has_react = any("react" in s for s in recorded_skills)
        has_nextjs = any("nextjs" in s for s in recorded_skills)
        check("D7.2", "routing.skills contains both react and nextjs paths",
              has_react and has_nextjs,
              f"react={has_react} nextjs={has_nextjs} skills={recorded_skills}")

        recorded_flags = sorted(blob_hit.get("routing", {}).get("flags", []))
        check("D7.3", "entry records both flags",
              recorded_flags == ["nextjs", "react"],
              f"got {recorded_flags!r}")
        check("D7.4", "entry records mode: explicit-flags",
              blob_hit["routing"].get("mode") == "explicit-flags",
              f"got {blob_hit['routing'].get('mode')!r}")


# ──────────────────────────────────────────────────────────────────────────────
# D8: every subcommand of cook_cache.py and cook_telemetry.py accepts --project

TELEMETRY = COOK_ROOT / "scripts" / "cook_telemetry.py"
# Required args per subcommand, so parsing succeeds past argparse's "required" check.
D8_REQUIRED = {
    "write": ["--fingerprint", "d8-fp", "--skills", "standards/react/SKILL.md"],
    "heal": ["--fingerprint", "d8-fp"],
}


def subcommands_of(script: Path) -> List[str]:
    """Enumerate subparser names by reading add_parser("name") calls in the source."""
    import ast
    names = []
    for node in ast.walk(ast.parse(script.read_text())):
        if (isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute)
                and node.func.attr == "add_parser" and node.args
                and isinstance(node.args[0], ast.Constant)):
            names.append(node.args[0].value)
    return names


def test_d8():
    print("D8 — every subcommand accepts --project")
    cache_cmds = subcommands_of(SCRIPT)
    tel_cmds = subcommands_of(TELEMETRY)
    check("D8.0", "subcommands enumerated from both parsers",
          len(cache_cmds) >= 4 and len(tel_cmds) >= 5,
          f"cache={cache_cmds} telemetry={tel_cmds}")
    with tempfile.TemporaryDirectory() as tmp:
        for i, cmd in enumerate(cache_cmds, 1):
            r = subprocess.run(
                [sys.executable, str(SCRIPT), cmd, "--project", tmp, *D8_REQUIRED.get(cmd, [])],
                capture_output=True, text=True)
            ok = r.returncode != 2 and "unrecognized arguments" not in r.stderr
            check(f"D8.c{i}", f"cook_cache.py {cmd} accepts --project", ok, r.stderr.strip()[-200:])
        for i, cmd in enumerate(tel_cmds, 1):
            # --cook-root points at the tmpdir so no real telemetry store is touched.
            r = subprocess.run(
                [sys.executable, str(TELEMETRY), "--cook-root", tmp, cmd, "--project", tmp,
                 *D8_REQUIRED.get(cmd, [])],
                capture_output=True, text=True)
            ok = r.returncode != 2 and "unrecognized arguments" not in r.stderr
            check(f"D8.t{i}", f"cook_telemetry.py {cmd} accepts --project", ok, r.stderr.strip()[-200:])


# ──────────────────────────────────────────────────────────────────────────────
# D9: /cook --setup is an agent-routed management flag (v1.7.0, plan D7)

RUN = COOK_ROOT / "scripts" / "cook_run.py"
STACK = COOK_ROOT / "scripts" / "cook_stack.py"


def test_d9():
    print("D9 — /cook --setup routing")
    proto = (COOK_ROOT / "refs" / "protocol-cook.md").read_text()
    step0 = proto.split("## Run")[0]
    skill = (COOK_ROOT / "SKILL.md").read_text()
    setup_line = next((ln for ln in skill.splitlines() if ln.startswith("Setup (")), "")
    check("D9.1", "protocol Step 0 sends --setup (+ --stack/--pm) to SKILL.md Setup",
          "`--setup`" in step0 and "SKILL.md Setup" in step0 and "--pm" in step0)
    flags_md = (COOK_ROOT / "FLAG-LIST.md").read_text()
    mgmt = flags_md.split("## Management")[1].split("## Shelf")[0]
    check("D9.2", "FLAG-LIST Management table lists --setup", "| `--setup" in mgmt)
    check("D9.3", "SKILL.md Setup: /cook --setup -> cook_stack.py setup dry run, --apply on yes",
          all(s in setup_line for s in ("/cook --setup", "cook_stack.py setup --project",
                                        "--stack", "--apply")))
    with tempfile.TemporaryDirectory() as tmp:
        (Path(tmp) / "package.json").write_text('{"name":"d9","dependencies":{"react":"19"}}')
        r = subprocess.run([sys.executable, str(STACK), "setup", "--project", tmp,
                            "--stack", "web", "--pm", "npm"], capture_output=True, text=True)
        check("D9.4", "cook_stack.py setup takes --stack/--pm pass-through (dry run, exit 0)",
              r.returncode == 0 and "Dry run" in r.stdout, (r.stderr or r.stdout).strip()[-200:])
        check("D9.5", "dry run changes nothing in the project",
              sorted(p.name for p in Path(tmp).iterdir()) == ["package.json"])
        for i, bad in enumerate(["setup", "set-up", "setups", "stack"], 6):
            r = subprocess.run([sys.executable, str(RUN), "--project", tmp, "--args", f"--{bad}"],
                               capture_output=True, text=True)
            check(f"D9.{i}", f"cook_run.py rejects --{bad} (agent strips/routes it first)",
                  r.returncode == 1 and f"unknown flag '{bad}'" in r.stderr, r.stderr.strip()[-200:])


def prune_test_entries() -> None:
    """Drop entries this script wrote (any run), kept only by an overlapping
    run's backup/restore. Real entries are never touched."""
    try:
        data = json.loads(ROUTING.read_text())
        entries = data.get("entries", {})
        mine = [k for k, e in entries.items()
                if isinstance(e, dict) and e.get("intent") == TEST_INTENT]
        if mine:
            for k in mine:
                del entries[k]
            ROUTING.write_text(json.dumps(data, indent=2))
    except (OSError, ValueError, AttributeError):
        pass


# ──────────────────────────────────────────────────────────────────────────────

def main():
    print(f"check-cook-args.py — cook_cache.py --flag/--prose acceptance tests (D1–D7)")
    print(f"cook root : {COOK_ROOT}")
    print(f"vocab     : {VOCAB}\n")

    lock_fd = os.open(TEST_LOCK, os.O_CREAT | os.O_RDWR, 0o600)
    fcntl.flock(lock_fd, fcntl.LOCK_EX)  # released when the process exits

    # Back up routing.json so tests never corrupt live cache state
    backup = ROUTING.read_text() if ROUTING.exists() else None
    try:
        test_d1()
        print()
        test_d2()
        print()
        test_d3()
        print()
        test_d4()
        print()
        test_d5()
        print()
        test_d6()
        print()
        test_d7()
        print()
        test_d8()
        print()
        test_d9()
    finally:
        if backup is not None:
            ROUTING.write_text(backup)
            prune_test_entries()
        elif ROUTING.exists():
            ROUTING.unlink()

    passed = sum(1 for _, ok, _ in results if ok)
    total = len(results)
    print(f"\n{'='*52}")
    print(f"Results: {passed}/{total} passed" + ("" if passed == total else
          f"  ({total - passed} failed)"))
    sys.exit(0 if passed == total else 1)


if __name__ == "__main__":
    main()
