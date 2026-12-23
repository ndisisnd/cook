#!/usr/bin/env python3
"""cook payload meter: bytes, tokens and sections of each fixture's payload.

Dev tool only (lives in tests/, never ships through install.sh). Stdlib only.

    python3 tests/measure_payload.py --baseline B.json --out payload.json

Reads the per-fixture `skill_list` from a routing_parity snapshot and compiles
each list with `scripts/cook_compile.py --skills <comma-joined> --cook-root
<repo> --out <temp file>`. The skill paths stay repo-relative, exactly as the
protocol passes them: the compiler derives its Universal / Domain / Concern
buckets and section headers from the `standards/<domain>/...` path parts, so an
absolute path would mis-bucket every section.

Recorded per fixture: files (skill-list length), bytes (payload size), tokens
(bytes / 4, rounded), sections (count), degraded (list). A TOTAL row sums
bytes, tokens and sections. Output has no timestamps and no temp paths, so it
is byte-reproducible.

Exit codes: 0 ok, 1 a fixture compiled with degraded files, 2 usage/input.
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
import tempfile
from pathlib import Path

COOK_ROOT = Path(__file__).resolve().parents[1]
COMPILE = COOK_ROOT / "scripts" / "cook_compile.py"


def measure(skill_list: list[str]) -> dict:
    with tempfile.TemporaryDirectory() as tmp:
        out = Path(tmp) / "payload.md"
        res = subprocess.run(
            [sys.executable, str(COMPILE), "--skills", ",".join(skill_list),
             "--cook-root", str(COOK_ROOT), "--out", str(out)],
            capture_output=True, text=True)
        if res.returncode != 0:
            raise RuntimeError(res.stderr.strip() or "compile failed")
        env = json.loads(res.stdout)
    return {
        "files": len(skill_list),
        "bytes": env["bytes"],
        "tokens": round(env["bytes"] / 4),
        "sections": len(env["sections"]),
        "degraded": env["degraded"],
    }


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--baseline", type=Path, required=True,
                    help="routing_parity JSON with per-fixture skill_list")
    ap.add_argument("--out", type=Path, required=True)
    args = ap.parse_args(argv)
    try:
        base = json.loads(args.baseline.read_text(encoding="utf-8"))
        data = {name: measure(fx["skill_list"]) for name, fx in sorted(base.items())}
    except (OSError, json.JSONDecodeError, KeyError, RuntimeError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    data["TOTAL"] = {k: sum(v[k] for n, v in data.items() if n != "TOTAL")
                     for k in ("files", "bytes", "tokens", "sections")}
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(data, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    w = max(len(n) for n in data)
    print(f"{'fixture':<{w}} {'files':>6} {'bytes':>9} {'tokens':>8} {'sections':>9}  degraded")
    for name, v in data.items():
        deg = ",".join(v["degraded"]) if "degraded" in v and v["degraded"] else "-"
        print(f"{name:<{w}} {v['files']:>6} {v['bytes']:>9} {v['tokens']:>8} {v['sections']:>9}  {deg}")
    print(f"payload -> {args.out}")
    return 1 if any(v.get("degraded") for v in data.values()) else 0


if __name__ == "__main__":
    sys.exit(main())
