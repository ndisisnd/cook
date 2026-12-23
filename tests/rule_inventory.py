#!/usr/bin/env python3
"""cook rule inventory: a guard rail that proves condensing lost no rule.

Dev tool only (lives in tests/, never ships through install.sh). Stdlib only.

    python3 tests/rule_inventory.py snapshot --out before.json [--root DIR]
    python3 tests/rule_inventory.py diff --before before.json --after after.json \\
        [--paths standards/react/SKILL.md ...] [--out report.md] \\
        [--approved DIR] [--all]

v2 (2026-12-16, cook v1.6.0 Phase 0)
------------------------------------
v1 counted a line as a rule only when it held a "hard word" (must, never…).
That saw 962 of 2,878 bullet lines; the rest could vanish unreported. v2
records EVERY bullet, numbered item and table body row outside code blocks,
and tags each one:

  rid       stable id: sha1(file + "\\n" + norm)[:10]
  line      1-based line number in the file (after frontmatter is stripped)
  hard      True when the line holds a hard word (the v1 definition)
  kind      "rule"     a normal rule line
            "pointer"  a line under a "References" heading, or a bare link
                       to another .md file (navigation, not a rule)
            "index"    any line of an `_INDEX.md` (routing, not a rule)
  severity  nearest severity heading: "Critical" | "Major" | "Minor",
            else the legacy "P0" | "P1", else None
  p0        True when any ancestor heading says P0 or Critical (v1 compat)

snapshot
--------
Walks every `standards/**/*.md`, strips YAML frontmatter, and records per file:
`tokens` (body bytes / 4), `fences` (code blocks), `versions`, `rules`.

diff
----
Per file, each before-rule is classified: kept (exact norm in same file),
reworded (SequenceMatcher >= 0.75 in same file), moved (same in another file),
lost (none of these).

Default mode (v1 compatible): only `hard` lines are compared; the run fails when
a P0/Critical rule is lost or a version string vanishes from a SKILL.md.

`--all`: compare every `kind == "rule"` line, not just hard ones.

`--approved PATH` (a JSON file, or a directory of *.json; implies --all):
strict mode for v1.6.0. Each file holds a list of drop entries:

  {"rid": "...", "file": "standards/x/SKILL.md", "text": "...",
   "reason": "drop:generic | drop:obsolete | drop:filler | minor |
              tool:<rule> | dup:<file> | merge:<file>",
   "verdict": "clear" | "grey", "approved": true | false | null}

  - FAIL when a lost rule has no entry with approved == true.
  - FAIL when an approved `dup:`/`merge:` entry's target file is missing from
    the after snapshot, or holds no line sharing >= 30% of the rule's content
    words (the content must really live there).
  - WARN when an approved entry's rule is still present (stale entry).
  Pointer and index lines never fail: deleting link lists and routing rows is
  expected.

Exit codes: 0 pass · 1 fail · 2 usage or input error.
"""
from __future__ import annotations

import argparse
import difflib
import hashlib
import json
import re
import sys
from collections import Counter
from pathlib import Path

COOK_ROOT_DEFAULT = Path(__file__).resolve().parents[1]
THRESHOLD = 0.75
TARGET_OVERLAP = 0.30

FRONTMATTER_RE = re.compile(r"\A---\n.*?\n---\n", re.DOTALL)
FENCE_RE = re.compile(r"^\s*(```|~~~)")
HEADING_RE = re.compile(r"^(#{1,6})\s+(.*?)\s*#*\s*$")
BULLET_RE = re.compile(r"^\s*(?:[-*]\s+|\d+[.)]\s+)")
TABLE_ROW_RE = re.compile(r"^\s*\|.*\|\s*$")
TABLE_SEP_RE = re.compile(r"^\s*\|?[\s:|-]+\|[\s:|-]*$")
HARD_RE = re.compile(
    r"\b(never|must|always|do not|don't|don’t|required|mandatory|only|avoid|prefer|forbidden)\b",
    re.IGNORECASE,
)
SEVERITY_RE = re.compile(r"\b(Critical|Major|Minor)\b")
LEGACY_RE = re.compile(r"\b(P0|P1)\b")
REFERENCES_RE = re.compile(r"\breferences?\b", re.IGNORECASE)
LINK_ONLY_RE = re.compile(r"\]\([^)]*\.md\)|`?(?:refs/|<SKILLS>/)[\w\-./]+\.md`?")
VERSION_RE = re.compile(
    r"\b(?:[A-Z][A-Za-z]+\s\d+(?:\.\d+)*[+x]?"   # Node 24, iOS 18+, Xcode 27
    r"|v\d+(?:\.\d+)*"                             # v4, v1.2.3
    r"|\d+\.(?:\d+|x)(?:\.(?:\d+|x))*\+?)"         # 16.x, 6.2+, 3.47
    r"(?![\w.]*\w)"
)
# Capitalised English words that precede a count, not a product version
# ("When 3+ sibling widgets", "Step 2", "Top 10").
NOT_PRODUCTS = {"when", "if", "over", "under", "top", "step", "steps", "phase", "level",
                "section", "rule", "rules", "item", "items", "about", "at", "up", "use", "with"}


def is_prose_number(v: str) -> bool:
    word = v.split()[0].lower() if " " in v else ""
    return word in NOT_PRODUCTS


STOP = set(
    "a an the and or of to in on for with by is are be as at it its this that "
    "use using not no do does from into when if then than via per only never "
    "must always".split()
)


def strip_frontmatter(text: str) -> str:
    return FRONTMATTER_RE.sub("", text, count=1)


def normalise(line: str) -> str:
    """Lowercase, drop markdown/backticks/punctuation, collapse whitespace."""
    s = re.sub(r"^\s*(?:[-*]\s+|\d+[.)]\s+)", "", line)
    s = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", s)  # links keep their label
    s = s.lower().replace("’", "'")
    s = re.sub(r"[^\w\s']", " ", s).replace("'", "")
    return re.sub(r"\s+", " ", s).strip()


def content_words(norm: str) -> set[str]:
    return {w for w in norm.split() if len(w) > 2 and w not in STOP}


def rid_of(path: str, norm: str) -> str:
    return hashlib.sha1(f"{path}\n{norm}".encode("utf-8")).hexdigest()[:10]


def _is_pointer(raw: str, norm: str, headings: list[str]) -> bool:
    if any(REFERENCES_RE.search(h) for h in headings[-1:]):
        return True
    if LINK_ONLY_RE.search(raw):
        rest = LINK_ONLY_RE.sub("", raw)
        return len(normalise(rest).split()) <= 8
    return False


def extract_rules(body: str, path: str = "") -> list[dict]:
    rules: list[dict] = []
    stack: list[tuple[int, str]] = []  # (level, heading text)
    in_fence = False
    lines = body.splitlines()
    is_index = path.endswith("_INDEX.md")
    for i, raw in enumerate(lines):
        if FENCE_RE.match(raw):
            in_fence = not in_fence
            continue
        if in_fence:
            continue
        h = HEADING_RE.match(raw)
        if h:
            level = len(h.group(1))
            while stack and stack[-1][0] >= level:
                stack.pop()
            stack.append((level, h.group(2)))
            continue
        is_table = bool(TABLE_ROW_RE.match(raw)) and not TABLE_SEP_RE.match(raw)
        if not (BULLET_RE.match(raw) or is_table):
            continue
        if is_table and i + 1 < len(lines) and TABLE_SEP_RE.match(lines[i + 1]) \
                and "-" in lines[i + 1]:
            continue  # table header row
        norm = normalise(raw)
        if not norm:
            continue
        headings = [t for _, t in stack]
        severity = None
        for t in reversed(headings):
            m = SEVERITY_RE.search(t) or LEGACY_RE.search(t)
            if m:
                severity = m.group(1)
                break
        kind = "index" if is_index else ("pointer" if _is_pointer(raw, norm, headings) else "rule")
        rules.append({
            "rid": rid_of(path, norm),
            "line": i + 1,
            "text": raw.strip(),
            "norm": norm,
            "section": headings[-1] if headings else "",
            "severity": severity,
            "hard": bool(HARD_RE.search(raw)),
            "kind": kind,
            "p0": any(("P0" in t) or ("Critical" in t) for t in headings),
        })
    return rules


def count_fences(body: str) -> int:
    n = sum(1 for ln in body.splitlines() if FENCE_RE.match(ln))
    return n // 2 + n % 2


def snapshot_file(path: Path, rel: str) -> dict:
    body = strip_frontmatter(path.read_text(encoding="utf-8"))
    return {
        "tokens": round(len(body.encode("utf-8")) / 4),
        "fences": count_fences(body),
        "versions": sorted(v for v in set(VERSION_RE.findall(body)) if not is_prose_number(v)),
        "rules": extract_rules(body, rel),
    }


def cmd_snapshot(args: argparse.Namespace) -> int:
    standards = args.root / "standards"
    if not standards.is_dir():
        print(f"error: {standards} not found", file=sys.stderr)
        return 2
    snap = {}
    for p in sorted(standards.rglob("*.md")):
        rel = str(p.relative_to(args.root))
        snap[rel] = snapshot_file(p, rel)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(snap, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    allr = [r for v in snap.values() for r in v["rules"]]
    kinds = Counter(r["kind"] for r in allr)
    hard = sum(1 for r in allr if r["hard"] and r["kind"] == "rule")
    tokens = sum(v["tokens"] for v in snap.values())
    print(f"snapshot: {len(snap)} files, {kinds['rule']} rule lines "
          f"({hard} hard), {kinds['pointer']} pointer, {kinds['index']} index, "
          f"{tokens} tokens -> {args.out}")
    return 0


# ------------------------------------------------------------------- diff

def _in_scope(rule: dict, all_lines: bool) -> bool:
    if "kind" not in rule:          # v1 snapshot: every stored line was hard
        return True
    if rule["kind"] != "rule":
        return all_lines            # pointers/index are tracked but never fail
    return all_lines or rule["hard"]


def best_match(norm: str, candidates: list[dict]) -> tuple[float, dict | None]:
    best, best_rule = 0.0, None
    for c in candidates:
        if c["norm"] == norm:
            return 1.0, c
        ratio = difflib.SequenceMatcher(None, norm, c["norm"]).ratio()
        if ratio > best:
            best, best_rule = ratio, c
    return best, best_rule


def classify_file(path: str, before: dict, after: dict, all_lines: bool) -> dict:
    after_file = after.get(path)
    same = [r for r in (after_file["rules"] if after_file else [])]
    same_norms = {r["norm"] for r in same}
    other = [(p, r) for p, f in after.items() if p != path for r in f["rules"]]
    out = {"kept": 0, "reworded": [], "moved": [], "lost": []}
    for rule in before[path]["rules"]:
        if not _in_scope(rule, all_lines):
            continue
        if rule["norm"] in same_norms:
            out["kept"] += 1
            continue
        ratio, match = best_match(rule["norm"], same)
        if match and ratio >= THRESHOLD:
            out["reworded"].append((rule, match, ratio))
            continue
        moved = None
        for p, r in other:
            if r["norm"] == rule["norm"]:
                moved = (p, r, 1.0)
                break
            s = difflib.SequenceMatcher(None, rule["norm"], r["norm"]).ratio()
            if s >= THRESHOLD and (moved is None or s > moved[2]):
                moved = (p, r, s)
        if moved:
            out["moved"].append((rule, moved[0], moved[1], moved[2]))
        else:
            out["lost"].append(rule)
    return out


def load_approved(path: Path) -> dict[str, dict]:
    files = sorted(path.glob("*.json")) if path.is_dir() else [path]
    entries: dict[str, dict] = {}
    for f in files:
        data = json.loads(f.read_text(encoding="utf-8"))
        for e in data if isinstance(data, list) else data.get("drops", []):
            entries[e["rid"]] = e
    return entries


def target_holds(rule: dict, target: str, after: dict) -> bool:
    f = after.get(target)
    if not f:
        return False
    want = content_words(rule["norm"])
    if not want:
        return True
    for r in f["rules"]:
        if len(want & content_words(r["norm"])) / len(want) >= TARGET_OVERLAP:
            return True
    return False


def cmd_diff(args: argparse.Namespace) -> int:
    try:
        before = json.loads(args.before.read_text(encoding="utf-8"))
        after = json.loads(args.after.read_text(encoding="utf-8"))
        approved = load_approved(args.approved) if args.approved else None
    except (OSError, json.JSONDecodeError, KeyError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    strict = approved is not None
    all_lines = args.all or strict
    paths = args.paths or sorted(before)
    unknown = [p for p in paths if p not in before]
    if unknown:
        print(f"error: not in before snapshot: {unknown}", file=sys.stderr)
        return 2

    fail = False
    rows, md, problems, warnings = [], [], [], []
    tally = Counter()
    after_rids = {r.get("rid") for f in after.values() for r in f["rules"]}
    for path in paths:
        res = classify_file(path, before, after, all_lines)
        b, a = before[path], after.get(path)
        gone = sorted(set(b["versions"]) - set(a["versions"])) if a else list(b["versions"])
        unapproved, p0_lost = [], []
        for r in res["lost"]:
            if r.get("kind", "rule") != "rule":
                tally["pointer/index removed"] += 1
                continue
            sev = r.get("severity") or "none"
            if strict:
                e = approved.get(r.get("rid", ""))
                if e and e.get("approved") is True:
                    tally[f"approved-dropped ({sev})"] += 1
                    reason = e.get("reason", "")
                    if reason.startswith(("dup:", "merge:")):
                        target = reason.split(":", 1)[1].strip()
                        if not target_holds(r, target, after):
                            problems.append(f"{path}:{r['line']} {reason} — target holds no "
                                            f"matching rule: {r['text'][:90]}")
                    continue
                unapproved.append(r)
                tally[f"UNAPPROVED LOST ({sev})"] += 1
            elif r["p0"]:
                p0_lost.append(r)
        if unapproved or p0_lost:
            fail = True
        if gone and path.endswith("/SKILL.md"):
            fail = True
        tally["kept"] += res["kept"]
        tally["reworded"] += len(res["reworded"])
        tally["moved"] += len(res["moved"])
        rows.append((path, sum(1 for r in b["rules"] if _in_scope(r, all_lines)),
                     res["kept"], len(res["reworded"]), len(res["moved"]),
                     len(res["lost"]), len(unapproved) if strict else len(p0_lost),
                     b["tokens"], a["tokens"] if a else 0,
                     b["fences"], a["fences"] if a else 0, len(gone)))
        if res["reworded"] or res["moved"] or res["lost"] or gone or not a:
            md.append(_file_report(path, res, gone, a is None, approved))
    if strict:
        for rid, e in approved.items():
            if e.get("approved") is True and rid in after_rids:
                warnings.append(f"stale entry (rule still present): {e.get('file')}: "
                                f"{e.get('text', '')[:80]}")
        if problems:
            fail = True

    _print_table(rows, "unappr" if strict else "lostP0")
    print("\n" + ", ".join(f"{k}: {v}" for k, v in sorted(tally.items())))
    for p in problems:
        print(f"FAIL {p}")
    for w in warnings[:20]:
        print(f"WARN {w}")
    if len(warnings) > 20:
        print(f"WARN … {len(warnings) - 20} more stale entries")
    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        head = "# Rule inventory diff\n\n" + f"Result: {'FAIL' if fail else 'PASS'}\n\n"
        extra = "".join(f"- FAIL {p}\n" for p in problems) + \
                "".join(f"- WARN {w}\n" for w in warnings)
        args.out.write_text(head + extra + "\n" + "\n".join(md) + "\n", encoding="utf-8")
        print(f"report -> {args.out}")
    print("FAIL" if fail else "OK")
    return 1 if fail else 0


def _file_report(path: str, res: dict, gone: list[str], missing: bool,
                 approved: dict | None) -> str:
    out = [f"## {path}", ""]
    if missing:
        out += ["File missing from after snapshot.", ""]
    if gone:
        out += ["Versions gone: " + ", ".join(f"`{v}`" for v in gone), ""]
    for r in res["lost"]:
        tag = ""
        if approved is not None and r.get("kind", "rule") == "rule":
            e = approved.get(r.get("rid", ""))
            tag = f" approved({e.get('reason')})" if e and e.get("approved") is True \
                else " UNAPPROVED"
        out += [f"- LOST{tag} (sev={r.get('severity')}, kind={r.get('kind', 'rule')}) "
                f"L{r.get('line', '?')} [{r['section']}] {r['text']}"]
    for old, new, ratio in res["reworded"]:
        out += [f"- REWORDED {ratio:.2f} (sev={old.get('severity')}) [{old['section']}]",
                f"  - before: {old['text']}", f"  - after: {new['text']}"]
    for old, dest, new, ratio in res["moved"]:
        out += [f"- MOVED {ratio:.2f} (sev={old.get('severity')}) [{old['section']}] -> {dest}",
                f"  - before: {old['text']}", f"  - after: {new['text']}"]
    out.append("")
    return "\n".join(out)


def _print_table(rows: list[tuple], last: str) -> None:
    hdr = ("file", "rules", "kept", "reword", "moved", "lost", last,
           "tok_b", "tok_a", "fen_b", "fen_a", "verGone")
    width = max([len(hdr[0])] + [len(r[0]) for r in rows])
    print(f"{hdr[0]:<{width}} " + " ".join(f"{h:>7}" for h in hdr[1:]))
    for r in rows:
        if r[3] or r[4] or r[5] or r[6] or r[7] != r[8] or r[11]:
            print(f"{r[0]:<{width}} " + " ".join(f"{v:>7}" for v in r[1:]))
    tot = [sum(r[i] for r in rows) for i in range(1, 12)]
    print(f"{'TOTAL':<{width}} " + " ".join(f"{v:>7}" for v in tot))


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = parser.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("snapshot", help="write a rule inventory JSON")
    s.add_argument("--out", type=Path, required=True)
    s.add_argument("--root", type=Path, default=COOK_ROOT_DEFAULT)
    s.set_defaults(func=cmd_snapshot)
    d = sub.add_parser("diff", help="compare two snapshots")
    d.add_argument("--before", type=Path, required=True)
    d.add_argument("--after", type=Path, required=True)
    d.add_argument("--paths", nargs="+", help="repo-relative paths to compare")
    d.add_argument("--out", type=Path, help="write a markdown report")
    d.add_argument("--all", action="store_true",
                   help="compare every rule line, not only hard-word lines")
    d.add_argument("--approved", type=Path,
                   help="approved-drop JSON file or directory (strict mode)")
    d.set_defaults(func=cmd_diff)
    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
