#!/usr/bin/env python3
"""Phase 0 / AC 0.2 — coverage parity check.

Every routable keyword in a standards/*/_INDEX.md **Keywords** column must appear
as an alias in tag-vocabulary.json — unless it is an intentional exclusion (a
generic/ambiguous token we deliberately do not route on).

Design notes (why this is not a naive last-cell scan):
  - The `security` shelf is intentionally NOT routed by the vocab (see its
    _INDEX.md scope note); it is excluded here so its rows never count.
  - Index tables vary in shape (some have a trailing `Load`/file column). We
    locate the column titled "Keywords" from each table's header row rather than
    assuming it is the last cell.
  - ALLOW_UNCOVERED holds tokens that are deliberately absent from the vocab
    because routing on them would fire false positives (bare language keywords,
    naming conventions, single punctuation, etc.). Edit it when the intent
    changes — do not "fix" parity by adding a generic alias.

Exits non-zero and lists any genuinely uncovered keywords.
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
STANDARDS = ROOT / "standards"
VOCAB = ROOT / "vocab" / "tag-vocabulary.json"

# Shelves that exist but are intentionally not routed by the auto-mode vocab.
# Currently empty; add a shelf name here to exempt it.
UNROUTED_SHELVES: set[str] = set()

# Tokens deliberately excluded from the vocab (too generic / ambiguous to route on).
ALLOW_UNCOVERED = {
    "!", "async", "await", "type", "types", "interface", "import", "export",
    "test", "tests", "scan", "process", "store", "screen", "act", "query",
    "naming", "convention", "lint", "fetch", "action", "boundary", "runtime",
    "output", "metadata", "telemetry", "coverage", "leak", "isolation", "task",
    "timer", "delegate", "mark", "@objc", "camelcase", "pascalcase",
    "boolean prefix", "description", "docstring", "enum value", "loader", "input",
    "deprecat", "api design guidelines", "argument label", "bridging header",
    "build settings", "language mode", "slow build", "string interpolation",
    "trailing closure", "type-checker", "parameterized", "commands", "anyview",
    "dateformatter", "focusedvalue", "foreach identity", "mvvm",
    "nsapplicationdelegateadaptor", "nsglasseffectview", "time profiler",
    "activation policy", "beachball", "draggable", "localized", "plural",
    "security-scoped", "@environment", "accessibilitylabel",
}


# v1.2.0 Phase 5b: keywords that stay in an `_INDEX.md` row to pick a ref inside an
# already-routed shelf, but are NOT vocab aliases because, as aliases, they would
# route a whole shelf on unrelated tasks (see improve/perf-v1.2.0/alias-audit.md).
# Per shelf, so a loose word is excused only where it selects a ref.
IN_SHELF_ONLY = {
    "android": {"composable", "recomposition", "webview", "keystore", "exported", "deep link", "app link", "biometric", "token", "r8", "proguard", "gradle", "agp", "signing", "release build", "target sdk", "google play", "edge-to-edge", "predictive back", "16 kb"},
    "kotlin": {"coroutine", "coroutines", "suspend", "flow", "dispatcher", "test", "tests", "kotest", "turbine", "spring", "spring boot", "jpa"},
    "rust": {"async", "tokio", "reqwest", "spawn", "deadlock", "unsafe", "ffi", "miri", "bindgen", "raw pointer", "semver", "crates.io", "public api", "publish", "library", "cargo feature"},
    "bash": {"posix", "alpine", "busybox", "dash", "debian", "macos", "portable", "cross-platform", "bash 3.2"},
    "css": {"accessibility", "arbitrary value", "breakpoint", "cascade", "clickjacking", "cn", "contain", "contrast", "custom property", "dark mode", "design token", "exfiltration", "expression", "gap", "grid", "intrinsic", "methodology", "nesting", "target size", "theming", "transition", "utility class"},
    "dart": {"extension", "late", "pattern", "record", "sealed", "switch"},
    "database": {"transaction"},
    "flutter": {"background", "build", "cd", "compute", "const", "deep link", "design token", "domain", "either", "failure", "feature", "fold", "infrastructure", "interceptor", "left", "localization", "mapper", "module", "pinning", "pipeline", "push", "redirect", "right", "robot", "singleton", "theme", "token refresh", "widget", "workflow"},
    "kubernetes": {"helm"},
    "graphql": {"batch", "cache", "codegen", "complexity", "connection", "cursor", "error", "global id", "integration test", "introspection", "mutation", "node", "payload", "persisted", "rate limit", "rover", "scalar", "schema", "schema registry", "subscription", "union"},
    "macos": {"dark mode", "instruments", "locale", "pkg", "sparkle", "staple"},
    "nextjs": {"bundling", "locale", "middleware", "playwright", "serialization", "session", "standalone", "streaming", "translation"},
    "react": {"accessibility", "act()", "composition", "controlled", "dialog component", "lazy", "menu component", "tabs component", "uncontrolled"},
    "supabase": {"apikey", "deno", "edge function", "policy", "publishable key", "realtime", "secret key", "storage bucket", "with check"},
    "python": {"uv", "dataframe", "testclient"},
    "go": {"sqlx"},  # also a Rust crate
    "swift": {"continuation", "extension", "instruments", "style", "weak"},
    "vue": {"navigation guard"},
    "typescript": {"secret", "token", "union", "validate", "validation"},
}


def index_keywords():
    """Yield (domain, keyword) from the Keywords column of each _INDEX.md table."""
    # v1.12.0: stack shelves the router reads in place (cook_route.STACK_SHELVES).
    sys.path.insert(0, str(ROOT / "scripts"))
    import cook_route
    stack_idx = [ROOT / "stacks" / d / "_INDEX.md" for d in cook_route.STACK_SHELVES]
    for idx in sorted(STANDARDS.glob("*/_INDEX.md")) + [i for i in stack_idx if i.is_file()]:
        domain = idx.parent.name
        if domain in UNROUTED_SHELVES:
            continue
        kw_col = None  # index of the "Keywords" column for the current table
        for line in idx.read_text().splitlines():
            stripped = line.strip()
            if not stripped.startswith("|"):
                kw_col = None  # table ended
                continue
            cells = [c.strip() for c in stripped.strip("|").split("|")]
            lower = [c.lower() for c in cells]
            # separator row (|---|---|) — ignore
            if all(set(c) <= {"-", " ", ":"} for c in cells if c):
                continue
            # header row — locate the Keywords column, then skip the row itself
            if "keywords" in lower:
                kw_col = lower.index("keywords")
                continue
            if kw_col is None or kw_col >= len(cells):
                continue
            for kw in cells[kw_col].split(","):
                kw = kw.strip().strip("`").strip()
                if kw:
                    yield domain, kw


def main():
    vocab = json.loads(VOCAB.read_text())
    aliases = {a.lower() for tag in vocab["tags"].values() for a in tag["aliases"]}

    missing = {}
    checked = 0
    for domain, kw in index_keywords():
        checked += 1
        low = kw.lower()
        if low in aliases or low in ALLOW_UNCOVERED or low in IN_SHELF_ONLY.get(domain, ()):
            continue
        missing.setdefault(domain, []).append(kw)

    if missing:
        n = sum(len(v) for v in missing.values())
        print(f"FAIL — {n} of {checked} routable keywords uncovered "
              f"(not an alias, not in ALLOW_UNCOVERED):\n")
        for domain in sorted(missing):
            print(f"  [{domain}] {', '.join(sorted(set(missing[domain])))}")
        print("\nAdd a real alias, or add the token to ALLOW_UNCOVERED if it is "
              "intentionally generic.")
        sys.exit(1)
    print(f"PASS — all {checked} routable index keywords covered "
          f"(alias or explicit exclusion).")


if __name__ == "__main__":
    main()
