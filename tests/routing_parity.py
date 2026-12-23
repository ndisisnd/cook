#!/usr/bin/env python3
"""cook routing parity: proves a change did not alter what routing loads.

Dev tool only (lives in tests/, never ships through install.sh). Stdlib only.

    python3 tests/routing_parity.py run  --fixtures DIR --out baseline.json
    python3 tests/routing_parity.py diff --baseline B.json --current C.json [--allow A.json]
    python3 tests/routing_parity.py --baseline B.json [--fixtures DIR] [--allow A.json]

The third form is the Phase gate: it runs the fixtures now and diffs the
result against the baseline in one step.

run
---
For each fixture dir under --fixtures (needs fixture.json with `paths`,
`flags`, `prose`), call scripts/cook_cache.py the way the protocol does:

  lookup   --project <fixture> --path <file> ...  [--flag <name> ...]
  classify --project <fixture> --path <file> ... --prose <prose>

Auto mode (no flags) calls lookup without prose (prose would make it
explicit-prose). Explicit-flags mode passes the flags and no prose to lookup,
so the mode stays cacheable; the fixture prose is ignored for the skill list
and is only used for the diagnostic classify call. Neither command writes the
routing cache.

Recorded per fixture (no timestamps, no absolute paths, so output is
byte-reproducible): mode, flags, fingerprint, routes, canonical_tags,
needs_llm, platform_ambiguous, domain_hints, concern_hints, frameworks,
skill_list.

Skill-list rule: implemented in scripts/cook_route.py (documented there). The
product (scripts/cook_run.py) imports the same functions, so this gate and the
shipped routing cannot drift.

diff
----
Exit 1 when any fixture's `skill_list` or `routes` differs from the baseline,
or a fixture is missing on either side, unless allow-listed. --allow takes a
JSON list of fixture names, or an object keyed by fixture name. Prints a
compact per-fixture diff.

Exit codes: 0 parity, 1 a fixture changed (not allow-listed), 2 usage/input.
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

COOK_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(COOK_ROOT / "scripts"))
CACHE = COOK_ROOT / "scripts" / "cook_cache.py"
PY = sys.executable
DEFAULT_FIXTURES = COOK_ROOT / "tests" / "fixtures" / "routing"
COMPARED = ("skill_list", "routes")


from cook_route import (  # noqa: E402  shared with scripts/cook_run.py
    glob_to_regex, pattern_matches, keyword_matches, refs_of, index_rows,
    domain_refs_auto, rel, skill_list_auto, skill_list_explicit,
)


# ----------------------------------------------------------------------- run

def call(sub: str, fixture_dir: Path, fx: dict, extra: list[str]) -> dict:
    cmd = [PY, str(CACHE), sub, "--project", str(fixture_dir)]
    for p in fx["paths"]:
        cmd += ["--path", p]
    cmd += extra
    res = subprocess.run(cmd, capture_output=True, text=True, cwd=str(COOK_ROOT))
    if res.returncode != 0:
        raise RuntimeError(f"{sub} failed for {fixture_dir.name}: {res.stderr.strip()}")
    return json.loads(res.stdout)


def run_fixture(fixture_dir: Path) -> dict:
    fx = json.loads((fixture_dir / "fixture.json").read_text(encoding="utf-8"))
    flags = [f.lstrip("-") for f in fx.get("flags", [])]
    prose = fx.get("prose", "")
    lk_extra: list[str] = []
    for f in flags:
        lk_extra += ["--flag", f]
    lk = call("lookup", fixture_dir, fx, lk_extra)
    cl = call("classify", fixture_dir, fx, ["--prose", prose])
    if flags:
        skills = skill_list_explicit(flags, "", cl["signals"]["files"],
                                     cl["signals"].get("content_hits"))
    else:
        skills = skill_list_auto(cl["routes"], fx["paths"], prose,
                                 hits=cl["signals"].get("content_hits"))
    sig = cl["signals"]
    return {
        "mode": lk["mode"],
        "flags": flags,
        "fingerprint": lk["fingerprint"],
        "routes": cl["routes"],
        "canonical_tags": cl["canonical_tags"],
        "needs_llm": cl["needs_llm"],
        "platform_ambiguous": cl["platform_ambiguous"],
        "domain_hints": sig["domain_hints"],
        "concern_hints": sig["concern_hints"],
        "frameworks": sig["frameworks"],
        "skill_list": skills,
    }


def run_all(fixtures: Path) -> dict:
    dirs = sorted(p for p in fixtures.iterdir() if (p / "fixture.json").is_file())
    if not dirs:
        raise RuntimeError(f"no fixtures under {fixtures}")
    return {d.name: run_fixture(d) for d in dirs}


def write_json(path: Path, data: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=1, sort_keys=True, ensure_ascii=False) + "\n",
                    encoding="utf-8")


def cmd_run(args) -> int:
    try:
        data = run_all(args.fixtures)
    except (RuntimeError, OSError, json.JSONDecodeError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    write_json(args.out, data)
    for name, r in data.items():
        print(f"{name:<20} {r['mode']:<15} routes={len(r['routes'])} skills={len(r['skill_list'])}"
              f" needs_llm={r['needs_llm']} platform_ambiguous={r['platform_ambiguous']}")
    print(f"baseline -> {args.out}")
    return 0


# ---------------------------------------------------------------------- diff

def load_allow(path: Path | None) -> set[str]:
    if not path:
        return set()
    raw = json.loads(path.read_text(encoding="utf-8"))
    return set(raw) if isinstance(raw, (list, dict)) else set()


def compare(base: dict, cur: dict, allow: set[str]) -> int:
    changed = 0
    for name in sorted(set(base) | set(cur)):
        b, c = base.get(name), cur.get(name)
        lines = []
        if b is None or c is None:
            lines.append("  fixture " + ("missing from baseline" if b is None else "missing from current"))
        else:
            for key in COMPARED:
                if b[key] != c[key]:
                    gone = [x for x in b[key] if x not in c[key]]
                    new = [x for x in c[key] if x not in b[key]]
                    lines.append(f"  {key}: -{len(gone)} +{len(new)}")
                    lines += [f"    - {x}" for x in gone] + [f"    + {x}" for x in new]
                    if not gone and not new:
                        lines.append("    (same members, different order)")
        if lines:
            ok = name in allow
            print(f"{name}: CHANGED{' (allow-listed)' if ok else ''}")
            print("\n".join(lines))
            if not ok:
                changed += 1
        else:
            print(f"{name}: same")
    print(f"{changed} fixture(s) changed")
    return 1 if changed else 0


def cmd_diff(args) -> int:
    try:
        base = json.loads(args.baseline.read_text(encoding="utf-8"))
        cur = json.loads(args.current.read_text(encoding="utf-8"))
        allow = load_allow(args.allow)
    except (OSError, json.JSONDecodeError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    return compare(base, cur, allow)


def cmd_check(args) -> int:
    try:
        base = json.loads(args.baseline.read_text(encoding="utf-8"))
        cur = run_all(args.fixtures)
        allow = load_allow(args.allow)
    except (RuntimeError, OSError, json.JSONDecodeError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    return compare(base, cur, allow)


def main(argv: list[str] | None = None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    if argv and argv[0].startswith("--") and argv[0] not in ("-h", "--help"):
        argv = ["check"] + argv
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = parser.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("run", help="route every fixture, write a JSON snapshot")
    r.add_argument("--fixtures", type=Path, default=DEFAULT_FIXTURES)
    r.add_argument("--out", type=Path, required=True)
    r.set_defaults(func=cmd_run)
    d = sub.add_parser("diff", help="compare two snapshots")
    d.add_argument("--baseline", type=Path, required=True)
    d.add_argument("--current", type=Path, required=True)
    d.add_argument("--allow", type=Path)
    d.set_defaults(func=cmd_diff)
    c = sub.add_parser("check", help="run now and diff against a baseline (Phase gate)")
    c.add_argument("--baseline", type=Path, required=True)
    c.add_argument("--fixtures", type=Path, default=DEFAULT_FIXTURES)
    c.add_argument("--allow", type=Path)
    c.set_defaults(func=cmd_check)
    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
