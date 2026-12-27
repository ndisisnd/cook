#!/usr/bin/env python3
"""Run every cook test and checker. Stdlib only; exits 1 if any fails.

    python3 tests/run_all.py            # everything that works offline
    COOK_NET_TESTS=1 python3 tests/run_all.py   # + tests that install packages

Two lanes run side by side. The shared lane holds everything that uses the
.agent-skills/ routing cache or reads standards/, one after another, because
test_payload_cache.py edits a standards file for a moment and restores it.
The free lane holds suites that work in their own temp folders.
"""
from __future__ import annotations

import os
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SHARED = [
    ["tests/check-cook-args.py"], ["tests/test_payload_cache.py"], ["tests/test_cook_run.py"],
    ["tests/check_shelves.py"], ["tests/check_protocol_bytes.py"], ["tests/check-vocab-parity.py"],
    ["scripts/check_index_routes.py"], ["scripts/check_freshness.py"], ["scripts/check_stacks.py"],
]
FREE = [
    ["tests/test_check_stacks.py"], ["tests/test_cook_detect.py"], ["tests/test_cook_hook.py"],
    ["tests/test_cook_layer.py"], ["tests/test_cook_pieces.py"], ["tests/test_cook_shell.py"], ["tests/test_cook_stack.py"],
    ["tests/test_cook_update.py"], ["tests/test_evals.py"],
]


def run(cmd: list[str]) -> tuple[str, int, float, str]:
    t = time.monotonic()
    r = subprocess.run([sys.executable, *cmd], cwd=ROOT, stdout=subprocess.PIPE,
                       stderr=subprocess.STDOUT, text=True)
    return cmd[0], r.returncode, time.monotonic() - t, r.stdout


def main() -> int:
    known = {c[0] for c in SHARED + FREE}
    missed = [p.name for p in (ROOT / "tests").glob("test_*.py") if f"tests/{p.name}" not in known]
    if missed:
        print(f"FAIL  not listed in run_all.py: {', '.join(sorted(missed))}")
        return 1
    failed = []

    def report(res: tuple[str, int, float, str]) -> None:
        name, code, secs, out = res
        last = (out.strip().splitlines() or [""])[-1]
        print(f"{'ok  ' if code == 0 else 'FAIL'}  {name}  {secs:.0f}s  {last[:100]}", flush=True)
        if code:
            failed.append(name)
            print(out[-6000:], flush=True)

    with ThreadPoolExecutor(max_workers=max(2, min(4, os.cpu_count() or 2))) as pool:
        shared = pool.submit(lambda: [run(c) for c in SHARED])
        for f in as_completed([pool.submit(run, c) for c in FREE]):
            report(f.result())
        for res in shared.result():
            report(res)
    total = len(SHARED) + len(FREE)
    print(f"\n{total - len(failed)}/{total} passed" + (f"; failed: {', '.join(failed)}" if failed else ""))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
