#!/usr/bin/env python3
"""Phase 2 acceptance tests: a cache hit returns the finished payload.

Runs the real scripts against the install's .agent-skills/ state. It backs up
routing.json first and restores it (checked with cmp) at the end. Test payloads
are removed. One source standard is edited for the stale test and always
restored from a byte backup. Exit 0 = all pass, 1 = any fail.

  python3 tests/test_payload_cache.py
"""
from __future__ import annotations

import filecmp
import hashlib
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

COOK_ROOT = Path(__file__).resolve().parents[1]
CACHE = COOK_ROOT / "scripts" / "cook_cache.py"
COMPILE = COOK_ROOT / "scripts" / "cook_compile.py"
STATE = COOK_ROOT / ".agent-skills"
ROUTING = STATE / "routing.json"
FIX = COOK_ROOT / "tests" / "fixtures" / "routing"
BASE = COOK_ROOT / "tests" / "fixtures" / "baseline.json"

results: list[tuple[str, bool, str]] = []


def check(cid: str, desc: str, ok: bool, detail: str = "") -> None:
    results.append((cid, ok, desc))
    print(f"  [{'PASS' if ok else 'FAIL'}] {cid}: {desc}" + ("" if ok else f"  -- {detail}"))


def run(script: Path, *args: str) -> dict:
    res = subprocess.run([sys.executable, str(script), *args], capture_output=True,
                         text=True, cwd=str(COOK_ROOT))
    if res.returncode != 0:
        raise RuntimeError(res.stderr.strip())
    return json.loads(res.stdout)


def lookup(name: str, flags: list[str]) -> dict:
    fx = json.loads((FIX / name / "fixture.json").read_text())
    args = ["lookup", "--project", str(FIX / name)]
    for p in fx["paths"]:
        args += ["--path", p]
    for f in flags:
        args += ["--flag", f.lstrip("-")]
    return run(CACHE, *args)


def compile_payload(fp: str, skills: list[str]) -> dict:
    out = STATE / f"payload-test-{fp}.md"
    return run(COMPILE, "--skills", ",".join(skills), "--cook-root", str(COOK_ROOT),
               "--out", str(out), "--manifest")


def write(fp: str, skills: list[str], env: dict, flags: list[str], with_payload=True) -> None:
    args = ["write", "--fingerprint", fp, "--skills", ",".join(skills),
            "--index", "standards/global/_INDEX.md"]
    for f in flags:
        args += ["--flag", f.lstrip("-")]
    if with_payload:
        args += ["--payload", env["path"]]
        # Mirror cook_run.py: pass the compiler's degraded list, so unreadable
        # skills are not misfiled as dropped_for_budget.
        if env.get("degraded"):
            args += ["--degraded", ",".join(env["degraded"])]
    run(CACHE, *args)


def scenario(name: str, flags: list[str], label: str) -> None:
    print(f"{label} ({name})")
    skills = json.loads(BASE.read_text())[name]["skill_list"]
    first = lookup(name, flags)
    fp = first["fingerprint"]
    ENTRY_FPS.append(fp)
    check(f"{label}.1", "first lookup is a miss", first["status"] == "miss", first["status"])

    env = compile_payload(fp, skills)
    payload = Path(env["path"])
    PAYLOADS.append(payload)
    write(fp, skills, env, flags)
    second = lookup(name, flags)
    check(f"{label}.2", "second lookup is hit with compile_needed false",
          second["status"] == "hit" and second["compile_needed"] is False,
          json.dumps({k: second.get(k) for k in ("status", "compile_needed", "stale_reason")}))
    p = second.get("payload", {})
    same = (p.get("path") == env["path"] and p.get("bytes") == env["bytes"]
            and p.get("sections") == env["sections"] and p.get("degraded") == env["degraded"]
            and p.get("metadata") == env["metadata"])
    check(f"{label}.3", "stored envelope equals the compile envelope", same,
          f"hit={p} compile={ {k: env[k] for k in ('path','bytes','sections','degraded','metadata')} }")

    # manifest offsets slice the payload exactly
    rows = json.loads(Path(env["manifest_path"]).read_text())
    raw = payload.read_bytes()
    sliced = b"\n\n---\n\n".join(raw[r["byte_start"]:r["byte_end"]] for r in rows)
    starts = all(raw[r["byte_start"]:r["byte_end"]].decode().startswith(r["header"]) for r in rows)
    check(f"{label}.4", "manifest slices rebuild the payload byte for byte",
          sliced == raw and starts and len(rows) == len(env["sections"]))

    # one source standard changes -> stale -> restore -> hit
    src = COOK_ROOT / skills[-1]
    backup = src.read_bytes()
    try:
        src.write_bytes(backup + b"\n<!-- test edit -->\n")
        stale = lookup(name, flags)
        check(f"{label}.5", "source edit makes the entry stale with a reason",
              stale["status"] == "stale" and stale.get("stale_reason", "").startswith("source-changed:"),
              json.dumps({k: stale.get(k) for k in ("status", "stale_reason")}))
    finally:
        src.write_bytes(backup)
    again = lookup(name, flags)
    check(f"{label}.6", "restoring the source makes it a hit again",
          again["status"] == "hit" and again["compile_needed"] is False, again["status"])

    # budget mismatch
    # (lookup with a different --budget must not reuse an unbudgeted payload)
    fx = json.loads((FIX / name / "fixture.json").read_text())
    args = ["lookup", "--project", str(FIX / name), "--budget", "1000"]
    for pth in fx["paths"]:
        args += ["--path", pth]
    for f in flags:
        args += ["--flag", f.lstrip("-")]
    b = run(CACHE, *args)
    check(f"{label}.7", "different --budget is stale", b["status"] == "stale"
          and b.get("stale_reason") == "budget-changed", b.get("stale_reason"))

    # payload deleted
    saved = payload.read_bytes()
    payload.unlink()
    gone = lookup(name, flags)
    check(f"{label}.8", "deleted payload file is stale",
          gone["status"] == "stale" and gone.get("stale_reason") == "payload-missing",
          json.dumps({k: gone.get(k) for k in ("status", "stale_reason")}))
    payload.write_bytes(saved)

    # legacy entry (no payload fields)
    write(fp, skills, env, flags, with_payload=False)
    legacy = lookup(name, flags)
    check(f"{label}.9", "legacy entry is hit with compile_needed true",
          legacy["status"] == "hit" and legacy["compile_needed"] is True and "payload" not in legacy,
          json.dumps({k: legacy.get(k) for k in ("status", "compile_needed")}))

    # payload path outside .agent-skills/
    write(fp, skills, env, flags)
    r = json.loads(ROUTING.read_text())
    outside = Path(tempfile.mkdtemp()) / "payload.md"
    shutil.copy(payload, outside)
    r["entries"][fp]["payload_path"] = str(outside)
    ROUTING.write_text(json.dumps(r))
    out = lookup(name, flags)
    check(f"{label}.10", "payload path outside .agent-skills/ is stale",
          out["status"] == "stale" and out.get("stale_reason") == "payload-path-outside-agent-skills",
          json.dumps({k: out.get(k) for k in ("status", "stale_reason")}))
    shutil.rmtree(outside.parent, ignore_errors=True)


ENTRY_FPS: list[str] = []
PAYLOADS: list[Path] = []


def standards_digest() -> str:
    h = hashlib.sha256()
    for f in sorted((COOK_ROOT / "standards").rglob("*")):
        if f.is_file():
            h.update(str(f.relative_to(COOK_ROOT)).encode())
            h.update(f.read_bytes())
    return h.hexdigest()


def main() -> int:
    digest0 = standards_digest()
    STATE.mkdir(exist_ok=True)
    backup = Path(tempfile.mkdtemp()) / "routing.json"
    had = ROUTING.exists()
    if had:
        shutil.copy(ROUTING, backup)
    try:
        scenario("node-api", [], "P1")
        scenario("react-nextjs", ["--react", "--nextjs"], "P2")
    finally:
        for p in PAYLOADS:
            p.unlink(missing_ok=True)
            p.with_suffix(".json").unlink(missing_ok=True)
        if had:
            shutil.copy(backup, ROUTING)
        else:
            ROUTING.unlink(missing_ok=True)
    if had:
        check("R.1", "routing.json restored byte-identical (cmp)",
              filecmp.cmp(backup, ROUTING, shallow=False))
    shutil.rmtree(backup.parent, ignore_errors=True)
    check("R.2", "no standards file left modified by the run", standards_digest() == digest0)
    failed = [r for r in results if not r[1]]
    print(f"\n{len(results) - len(failed)}/{len(results)} passed")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
