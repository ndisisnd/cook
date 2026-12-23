#!/usr/bin/env python3
"""cook routing: derive the skill list from routes (auto) or flags (explicit).

One implementation shared by the product (scripts/cook_run.py) and the gate
(verify/routing_parity.py). Stdlib only. No I/O besides reading standards/
and the allow-listed stack shelves (STACK_SHELVES).

Stack shelves (v1.12.0): a domain with no `standards/<d>/` folder whose name is
on STACK_SHELVES is read in place from `stacks/<d>/` (its SKILL.md, refs/ and
_INDEX.md), so the stack's rules serve every task of that language without a
copy. Paths are then `stacks/<d>/SKILL.md` and `stacks/<d>/refs/<r>.md`; every
rule below applies unchanged. Content signals of a stack shelf are scanned in
that language's files only (STACK_EXTS); every other shelf's signals are
scanned in SCAN_EXTS files only, so the two never mix.

Skill-list rule (deterministic; keep it identical before and after each phase)
-------------------------------------------------------------------------
Paths are relative to the cook root. Order: global entries first (SKILL.md,
then refs sorted by name), then each domain in sorted order (SKILL.md, then
refs sorted by name). A path appears once.

Auto mode (protocol-manual.md Steps 3-5):
  * `standards/global/SKILL.md` always (P0).
  * For each `concern:<c>` route: `standards/global/refs/<c>.md`.
  * For each `domain:<d>` route: `standards/<d>/SKILL.md`, plus the shelf's
    core refs (see below), plus the refs the domain `_INDEX.md` selects. Each markdown table row of the index whose
    first cell reads `<d> -> <ref> ref` (or `<d> -> <ref>`) names
    `refs/<ref>.md`. A row such as `database -> PostgreSQL refs` names every
    ref whose stem starts with `postgresql-`. The SKILL row (`**<d>**`) never
    selects a ref. A ref row selects its file when ANY of:
      - one of its file patterns matches a path. Patterns are comma-separated
        backticked globs: `**` crosses directories, `*` does not cross `/`,
        `{a,b}` is alternation, `**/` may match zero directories. A pattern
        with no `/` also matches any file basename. Pattern `—` means none.
      - one of its content signals occurs in a touched file. A content signal
        is a backticked token `content:<literal>` in the file-pattern cell
        (for example `content:@testing-library`). It is a case-sensitive
        literal, word-bounded on any side that is a word character. The scan is
        done once per run by `scan_contents` (first 256 KB of each touched source file)
        and reaches this module as `hits`.
      - one of its keywords occurs in the task text (case-insensitive,
        word-bounded). Keywords are comma-separated cells.
    Exception (v1.13.0): on a Cypress-only task (`cypress_only`) the typescript
    and react `testing` refs stay out: they cover Vitest, Jest and Testing Library.

Core refs (auto mode only): a shelf `_INDEX.md` may carry one line
`Core refs (auto mode): hooks, performance, global/error-handling`. Each name is
a ref of that shelf (`hooks` -> `refs/hooks.md`) or `global/<concern>` (a global
concern ref). The listed refs load whenever the domain routes in auto mode (or
explicit prose without flags), with no keyword or file match needed. Explicit
flags ignore the line: a bare flag already loads every pattern-free ref, and
`:all` loads the full shelf.

Explicit mode (protocol-explicit.md "Path list"; no P0):
  * `global` -> global SKILL.md + every global ref.
  * concern flag (a stem of standards/global/refs) -> that ref only.
  * `<d>:all` -> `standards/<d>/SKILL.md` plus every `standards/<d>/refs/*.md`
    (the full shelf; `all` is reserved and no ref may use that stem).
  * bare domain flag `<d>`: `standards/<d>/SKILL.md`; with any `<d>:<ref>`
    flag for the same domain -> plus only those refs (plus prose keyword
    matches); otherwise plus every ref with NO file pattern and NO content signal in the
    index (always loads), plus the patterned refs whose pattern matches
    `paths` or whose content signal is in `hits`, plus the
    refs whose index keywords occur in the prose. Bare, no prose, no files
    -> every ref of the shelf, reported as a `no_file_signals` fallback.
  * `<d>:<ref>` with no bare `<d>` -> that ref only.
  * Co-loaded shelves (CO_SHELVES): a bare or `:all` flag of a platform shelf
    also loads its shared shelf the same way, unless that shelf is flagged
    itself. `--ios` / `--macos` add `apple` (bare); `--ios:all` adds
    `apple:all`; `--ios --ios:<ref>` adds only `apple/SKILL.md`. Auto mode
    needs no rule here: the vocab routes the `ios` and `macos` tags to
    `domain:apple` too.
"""
from __future__ import annotations

import json
import re
from pathlib import Path

CONTENT_PREFIX = "content:"
SCAN_BYTES = 256 * 1024
SCAN_FILES = 200
SCAN_EXTS = {".ts", ".tsx", ".js", ".jsx", ".mjs", ".cjs", ".mts", ".cts"}

COOK_ROOT = Path(__file__).resolve().parent.parent

# v1.12.0: domains read from stacks/<d>/ when standards/<d>/ is missing. An
# explicit allow-list: a stack folder alone (stacks/go/) never routes.
STACK_SHELVES = ("python",)
# Source files whose content a stack shelf's `content:` signals are matched in.
STACK_EXTS = {"python": {".py", ".pyi"}}

# Explicit mode: platform shelf -> the shared shelf it always needs.
CO_SHELVES = {"ios": "apple", "macos": "apple"}


# ------------------------------------------------------------------ globbing

def glob_to_regex(pat: str) -> re.Pattern:
    i, out, n = 0, "", len(pat)
    while i < n:
        c = pat[i]
        if pat.startswith("**/", i):
            out += "(?:.*/)?"
            i += 3
        elif pat.startswith("**", i):
            out += ".*"
            i += 2
        elif c == "*":
            out += "[^/]*"
            i += 1
        elif c == "?":
            out += "[^/]"
            i += 1
        elif c == "{":
            j = pat.find("}", i)
            if j == -1:
                out += re.escape(c)
                i += 1
            else:
                alts = pat[i + 1:j].split(",")
                out += "(?:" + "|".join(re.escape(a) for a in alts) + ")"
                i = j + 1
        else:
            out += re.escape(c)
            i += 1
    return re.compile(r"\A" + out + r"\Z")


def pattern_matches(pat: str, paths: list[str]) -> bool:
    rx = glob_to_regex(pat)
    for p in paths:
        if rx.match(p):
            return True
        if "/" not in pat and rx.match(p.rsplit("/", 1)[-1]):
            return True
    return False


def keyword_matches(kw: str, prose: str) -> bool:
    kw = kw.strip()
    if not kw or kw == "—":
        return False
    return re.search(r"(?<![A-Za-z0-9_])" + re.escape(kw) + r"(?![A-Za-z0-9_])",
                     prose, re.IGNORECASE) is not None


# ------------------------------------------------------------------ shelves

def is_stack_shelf(domain: str) -> bool:
    """True when `domain` is served from stacks/<d>/ (allow-listed, no standards/<d>/)."""
    return (domain in STACK_SHELVES
            and not (COOK_ROOT / "standards" / domain).is_dir()
            and (COOK_ROOT / "stacks" / domain / "SKILL.md").is_file())


def shelf_base(domain: str) -> str:
    """Folder of a shelf relative to the cook root: standards/<d> or stacks/<d>."""
    return f"stacks/{domain}" if is_stack_shelf(domain) else f"standards/{domain}"


def shelf_domains() -> list[str]:
    """Every shelf with an _INDEX.md: the standards shelves plus the stack shelves."""
    out = {p.parent.name for p in (COOK_ROOT / "standards").glob("*/_INDEX.md")}
    out |= {d for d in STACK_SHELVES
            if is_stack_shelf(d) and (COOK_ROOT / shelf_base(d) / "_INDEX.md").is_file()}
    return sorted(out)


def project_copies(project) -> list[str]:
    """Stack shelves the project already holds as its own skill copy
    (`.claude/skills/cook-<d>/`, written by stack setup). The router then leaves
    that shelf out of the payload: the project's copy wins, whatever its version."""
    if project is None:
        return []
    root = Path(project)
    return [d for d in STACK_SHELVES if (root / ".claude" / "skills" / f"cook-{d}").is_dir()]


def drop_project_copies(skills: list[str], copies: list[str]) -> list[str]:
    """`skills` without the files of every shelf in `copies`."""
    if not copies:
        return list(skills)
    gone = tuple(f"stacks/{d}/" for d in copies)
    return [s for s in skills if not s.startswith(gone)]


# ------------------------------------------------------------ Cypress files

# v1.13.0: Cypress uses `describe(` and `it(` too, but Vitest/Jest and Testing
# Library advice is wrong inside a Cypress test.
CYPRESS_FILE_RE = re.compile(
    r"(?:^|/)cypress/|(?:^|/)cypress\.(?:config\.[a-z]+|env\.json)$|\.cy\.[jt]sx?$", re.I)
CYPRESS_PROSE_RE = re.compile(r"(?<![A-Za-z0-9_])cypress(?![A-Za-z0-9_])", re.I)
UNIT_TEST_PROSE_RE = re.compile(
    r"(?<![A-Za-z0-9_])(?:vitest|jest|testing[- ]library|rtl|msw|unit tests?)(?![A-Za-z0-9_])", re.I)
UNIT_TEST_FILE_RE = re.compile(r"\.(?:test|spec)\.[cm]?[jt]sx?$|(?:^|/)__tests__/", re.I)
# (shelf, ref) pairs written for the other test runners.
UNIT_TEST_REFS = {"typescript": "testing", "react": "testing"}


def is_cypress_file(path: str) -> bool:
    return CYPRESS_FILE_RE.search(path) is not None


def cypress_only(paths: list[str], prose: str, hits: dict | None = None) -> bool:
    """True when the task's tests are Cypress tests and nothing points at another
    runner: no other test file or test content is touched, and the text names none."""
    if not (any(is_cypress_file(p) for p in paths) or CYPRESS_PROSE_RE.search(prose or "")):
        return False
    if UNIT_TEST_PROSE_RE.search(prose or ""):
        return False
    if any(UNIT_TEST_FILE_RE.search(p) and not is_cypress_file(p) for p in paths):
        return False
    return not any(content_hit(row, hits) for d, ref in UNIT_TEST_REFS.items()
                   for row in index_rows(d) if ref in row["refs"])


# ------------------------------------------------------- Kubernetes manifests

# v1.13.0: a manifest is an ordinary .yaml file, so only its content tells.
YAML_EXTS = {".yaml", ".yml"}
K8S_API_RE = re.compile(r"""(?m)^apiVersion:[ \t]*["']?([^\s"'#].*?)["']?[ \t]*(?:#.*)?\r?$""")
K8S_KIND_RE = re.compile(r"""(?m)^kind:[ \t]*["']?([A-Z]\w*|\{\{.*)""")
# Tools that borrow the apiVersion + kind shape for files no cluster ever gets.
NOT_K8S_API_RE = re.compile(
    r"^(?:backstage\.io|skaffold|eksctl\.io|kind\.x-k8s\.io|openslo|k3d\.io|ctlptl\.dev|kuttl\.dev"
    r"|chainsaw\.kyverno\.io|cli\.kyverno\.io|krew\.googlecontainertools\.github\.com|kpt\.dev"
    r"|deploy\.cloud\.google\.com|k0sctl\.k0sproject\.io|kops\.k8s\.io|kubeadm\.k8s\.io|audit\.k8s\.io"
    r"|apiserver(?:\.config)?\.k8s\.io|(?:kubelet|kubescheduler)\.config\.k8s\.io)/", re.I)


def is_k8s_manifest(text: str) -> bool:
    """True when one YAML document has `apiVersion:` and `kind:` at the start of a
    line and is not another tool's config. Never parses: Helm templates are not YAML."""
    for doc in re.split(r"(?m)^---(?:[ \t].*)?\r?$", text.lstrip("\ufeff")):
        api, kind = K8S_API_RE.search(doc), K8S_KIND_RE.search(doc)
        if not api or not kind or NOT_K8S_API_RE.match(api.group(1)):
            continue
        if api.group(1) == "v1" and kind.group(1) == "Config":      # a kubeconfig
            continue
        return True
    return False


def touches_kubernetes(project, files: list[str]) -> bool:
    """True when a touched file is a Kubernetes manifest, a Kustomize file or part
    of a Helm chart. Reads at most SCAN_FILES .yaml/.yml files, counted apart from
    the source files `scan_contents` reads, so no other task's cache key changes."""
    root = Path(project).resolve()
    yamls = 0
    for f in sorted(files):
        p = Path(f)
        name = p.name.lower()
        if name in ("chart.yaml", "kustomization.yaml", "kustomization.yml"):
            return True
        full = (root / f).resolve()
        if root not in full.parents:
            continue
        # chart/values*.yaml, chart/templates/**
        chart = next((d for d in full.parents if d.name == "templates" and root in d.parents), None)
        if chart is not None and (chart.parent / "Chart.yaml").is_file():
            return True
        if p.suffix.lower() not in YAML_EXTS:
            continue
        if name.startswith("values") and (full.parent / "Chart.yaml").is_file():
            return True
        if yamls < SCAN_FILES:
            yamls += 1
            if is_k8s_manifest(_read_small(full)):
                return True
    return False


# --------------------------------------------------------- Cloudflare projects

CLOUDFLARE_CONFIGS = ("wrangler.toml", "wrangler.json", "wrangler.jsonc",
                      "wrangler.config.ts", "cloudflare.config.ts")
CLOUDFLARE_CODE_EXTS = {".ts", ".mts", ".js", ".mjs"}


def touches_cloudflare(project, files: list[str]) -> bool:
    """True when a touched file is a Cloudflare config, or script code whose nearest
    package folder holds one. UI files (.tsx, .jsx) and Cypress tests do not count."""
    root = Path(project).resolve()
    seen: dict[Path, bool] = {}
    for f in sorted(files)[:SCAN_FILES]:
        p = Path(f)
        if p.name.lower() in CLOUDFLARE_CONFIGS:
            return True
        if p.suffix.lower() not in CLOUDFLARE_CODE_EXTS or is_cypress_file(f):
            continue
        full = (root / f).resolve()
        if root not in full.parents:
            continue
        for d in full.parents:
            if d not in seen:
                seen[d] = any((d / c).is_file() for c in CLOUDFLARE_CONFIGS)
            if seen[d]:
                return True
            if d == root or (d / "package.json").is_file():
                break
    return False


# ------------------------------------------------------------ database engine

# v1.12.2: the database shelf is written for PostgreSQL. On a task that is
# clearly MySQL or SQLite its Postgres files are wrong advice, so the router
# leaves them out. Unknown or mixed evidence keeps the shelf.
ENGINE_PROSE = {
    "postgres": r"postgres(?:ql)?|psql|plpgsql|pgbouncer|supabase",
    "mysql": r"mysql2?|mariadb|innodb",
    "sqlite": r"sqlite3?|better-sqlite3|libsql|cloudflare d1|d1 (?:database|migration)s?",
}
ENGINE_SQL = {
    "postgres": r"timestamptz|bigserial|serial|plpgsql|concurrently|as\s+identity|row\s+level\s+security",
    "mysql": r"engine\s*=\s*innodb|auto_increment|utf8mb4",
    "sqlite": r"autoincrement|pragma\s+\w+|without\s+rowid",
}
ENGINE_ORM = {"postgresql": "postgres", "postgres": "postgres", "cockroachdb": "postgres",
              "mysql": "mysql", "sqlite": "sqlite", "turso": "sqlite"}
ENGINE_DEPS = {
    "postgres": {"pg", "postgres", "pg-promise", "@neondatabase/serverless", "@vercel/postgres",
                 "@supabase/supabase-js", "@prisma/adapter-pg", "@prisma/orm-postgres", "@electric-sql/pglite",
                 "psycopg", "psycopg2", "psycopg2-binary", "asyncpg", "supabase",
                 "github.com/lib/pq", "github.com/jackc/pgx"},
    "mysql": {"mysql", "mysql2", "mariadb", "@planetscale/database", "@prisma/adapter-mariadb",
              "@prisma/orm-mysql", "@prisma/orm-mariadb",
              "pymysql", "mysqlclient", "aiomysql", "asyncmy", "mysql-connector-python",
              "github.com/go-sql-driver/mysql"},
    "sqlite": {"sqlite3", "better-sqlite3", "@libsql/client", "@prisma/adapter-better-sqlite3",
               "@prisma/adapter-libsql", "@prisma/orm-sqlite", "expo-sqlite",
               "@tursodatabase/database", "@tursodatabase/serverless", "aiosqlite",
               "github.com/mattn/go-sqlite3", "modernc.org/sqlite"},
}
# Redis rules share database/SKILL.md, so a task that names Redis keeps that file.
REDIS_RE = re.compile(r"(?<![A-Za-z0-9_])(?:redis|valkey|ioredis|ttl|eviction)(?![A-Za-z0-9_])", re.I)


D1_BINDING_RE = re.compile(r'''(?m)^\s*(?:\[\[(?:env\.[\w-]+\.)?d1_databases\]\]|"d1_databases"\s*:|[^/\n]*\bbindings\.d1\()''')


def _one_engine(found: set) -> str | None:
    """The only engine found; "mixed" when several; None when nothing was found."""
    return None if not found else next(iter(found)) if len(found) == 1 else "mixed"


def _engines_in(text: str, table: dict) -> set:
    return {e for e, pat in table.items()
            if re.search(r"(?<![A-Za-z0-9_])(?:" + pat + r")(?![A-Za-z0-9_])", text, re.I)}


def _read_small(p: Path) -> str:
    try:
        with p.open("rb") as fh:
            return fh.read(SCAN_BYTES).decode("utf-8", errors="ignore")
    except OSError:
        return ""


def _folder_engine(d: Path) -> str | None:
    """Engine a project folder declares: ORM config first, then driver packages."""
    found = set()
    for f in [d / "prisma" / "schema.prisma", d / "schema.prisma",
              *sorted((d / "prisma" / "schema").glob("*.prisma"))]:
        found |= {ENGINE_ORM[v] for v in re.findall(r'(?m)^\s*provider\s*=\s*"([^"]+)"', _read_small(f))
                  if v in ENGINE_ORM}
    for f in sorted(d.glob("drizzle.config.*")):
        found |= {ENGINE_ORM[v] for v in re.findall(r"""dialect\s*:\s*["']([^"']+)["']""", _read_small(f))
                  if v in ENGINE_ORM}
    if (d / "supabase" / "config.toml").is_file():
        found.add("postgres")
    if found:
        return _one_engine(found)
    names, dev = set(), set()
    try:
        pkg = json.loads(_read_small(d / "package.json") or "{}")
    except ValueError:
        pkg = {}
    for key in ("dependencies", "devDependencies", "peerDependencies", "optionalDependencies"):
        if isinstance(pkg, dict) and isinstance(pkg.get(key), dict):
            (dev if key == "devDependencies" else names).update(pkg[key])
    # SQLite as a dev dependency is usually a test stand-in for the real database.
    names |= dev - ENGINE_DEPS["sqlite"]
    for f in [d / "pyproject.toml", *sorted(d.glob("requirements*.txt"))]:
        names |= {n.lower() for n in re.findall(r"""(?m)(?:^|["'])\s*([A-Za-z][A-Za-z0-9_-]*)""", _read_small(f))}
    names |= {re.sub(r"/v\d+$", "", n) for n in re.findall(r"(?m)^\s*(?:require\s+)?(\S+/\S+)\s+v\d", _read_small(d / "go.mod"))}
    engines = {e for e, deps in ENGINE_DEPS.items() if deps & names}
    # Cloudflare D1 is SQLite (v1.13.0). Starter configs carry it commented out.
    if any(D1_BINDING_RE.search(_read_small(d / c)) for c in CLOUDFLARE_CONFIGS):
        engines.add("sqlite")
    return _one_engine(engines)


def db_engine(project, files: list[str], text: str) -> str | None:
    """`mysql` or `sqlite` when the evidence names only that engine, else None
    (PostgreSQL, unknown or mixed: the database shelf stays). The first source
    that says anything decides: task text, touched .sql files, then the nearest
    folder of each touched file that declares an engine."""
    def verdict(e):
        return e if e in ("mysql", "sqlite") else None

    said = _one_engine(_engines_in(text or "", ENGINE_PROSE))
    if said:
        return verdict(said)
    if project is None:
        return None
    root = Path(project).resolve()
    inside = [p for p in ((root / f).resolve() for f in sorted(files)[:SCAN_FILES])
              if root in p.parents]
    found = set()
    for p in inside:
        if p.suffix.lower() == ".sql":
            found |= _engines_in(_read_small(p), ENGINE_SQL)
    if found:
        return verdict(_one_engine(found))
    seen: dict[Path, str | None] = {}
    for start in {p.parent for p in inside} or {root}:
        for d in [start, *start.parents]:
            if d not in seen:
                seen[d] = _folder_engine(d)
            if seen[d]:
                found.add(seen[d])
                break
            if d == root:
                break
    return verdict(_one_engine(found))


def drop_wrong_engine(skills: list[str], engine: str | None, text: str) -> list[str]:
    """`skills` without the PostgreSQL files when the task's engine is another one.
    A SQLite task gets the shelf's SQLite ref in their place (v1.12.3)."""
    if not engine or rel("supabase") in skills:
        return list(skills)
    keep = {rel("database")} if REDIS_RE.search(text or "") else set()
    base = shelf_base("database") + "/"
    kept = [s for s in skills if not s.startswith(base) or s in keep]
    if engine == "sqlite" and any(s.startswith(base) for s in skills):
        kept.append(rel("database", "sqlite"))
    return kept


# --------------------------------------------------------------- index parse

ARROW_RE = re.compile(r"→\s*([^|]+?)\s*(?:ref|refs)?\s*$")


def refs_of(domain: str) -> list[str]:
    d = COOK_ROOT / shelf_base(domain) / "refs"
    return sorted(p.stem for p in d.glob("*.md")) if d.is_dir() else []


def index_rows(domain: str) -> list[dict]:
    """Rows of the domain _INDEX.md that name a ref: {refs, patterns, keywords}."""
    idx = COOK_ROOT / shelf_base(domain) / "_INDEX.md"
    if not idx.exists():
        return []
    have = refs_of(domain)
    rows = []
    for line in idx.read_text(encoding="utf-8").splitlines():
        if not line.lstrip().startswith("|"):
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) < 3:
            continue
        m = ARROW_RE.search(cells[0].replace("**", ""))
        if not m:
            continue
        name = m.group(1).strip()
        if name in have:
            names = [name]
        else:
            prefix = name.lower().replace(" ", "-") + "-"
            names = [r for r in have if r.startswith(prefix)]
        toks = re.findall(r"`([^`]+)`", cells[1])
        pats = [t for t in toks if not t.startswith(CONTENT_PREFIX)]
        cont = [t[len(CONTENT_PREFIX):] for t in toks if t.startswith(CONTENT_PREFIX)]
        kws = [k.strip() for k in cells[2].split(",") if k.strip()]
        rows.append({"refs": names, "patterns": pats, "contents": cont, "keywords": kws})
    return rows


CORE_RE = re.compile(r"^\s*>?\s*Core refs \(auto mode\):\s*(.+?)\s*$", re.M)


def core_names(domain: str) -> list[str]:
    """Names on the shelf's `Core refs (auto mode):` line, as written (no validation)."""
    idx = COOK_ROOT / shelf_base(domain) / "_INDEX.md"
    if not idx.exists():
        return []
    m = CORE_RE.search(idx.read_text(encoding="utf-8"))
    if not m:
        return []
    return [t.strip().strip("`").rstrip(".").strip() for t in m.group(1).split(",")
            if t.strip().strip("`").rstrip(".").strip()]


def core_refs(domain: str) -> list[str]:
    """Own-shelf core refs of `domain` (stems that exist in standards/<d>/refs)."""
    have = set(refs_of(domain))
    return sorted(n for n in core_names(domain) if "/" not in n and n in have)


def core_concerns(domain: str) -> list[str]:
    """Global concern refs the shelf lists as core (`global/<concern>`)."""
    have = set(refs_of("global"))
    out = []
    for n in core_names(domain):
        d, _, r = n.partition("/")
        if d == "global" and r in have:
            out.append(r)
    return sorted(out)


# ------------------------------------------------------------- content scan

def _token_regex(tok: str) -> re.Pattern:
    left = r"(?<![A-Za-z0-9_])" if re.match(r"\w", tok[0]) else ""
    right = r"(?![A-Za-z0-9_])" if re.match(r"\w", tok[-1]) else ""
    return re.compile(left + re.escape(tok) + right)


def content_tokens_by_ext() -> dict[str, list[str]]:
    """{extension: sorted unique `content:` tokens scanned in files of that
    extension}. Standards shelves feed SCAN_EXTS; a stack shelf feeds only its
    STACK_EXTS, so a Python signal is never looked for in a .ts file."""
    out: dict[str, set] = {}
    for d in shelf_domains():
        toks = {t for row in index_rows(d) for t in row["contents"] if t}
        if not toks:
            continue
        exts = STACK_EXTS.get(d, set()) if is_stack_shelf(d) else SCAN_EXTS
        for e in exts:
            out.setdefault(e, set()).update(toks)
    return {e: sorted(t) for e, t in out.items()}


def content_tokens() -> list[str]:
    """Every `content:` token of every shelf index, sorted and unique."""
    return sorted({t for toks in content_tokens_by_ext().values() for t in toks})


def scan_contents(project: Path, files: list[str]) -> dict[str, list[str]]:
    """{path: [tokens]} for touched files that contain an index content signal.

    Reads at most SCAN_FILES source files per group (SCAN_EXTS: ts, tsx, js, jsx, mjs, cjs,
    mts, cts, plus each stack shelf's STACK_EXTS such as py, pyi; never manifests
    or lockfiles, whose dependency lists name every tool) and SCAN_BYTES bytes of
    each; a file is matched only against the tokens of its extension; skips files that are missing,
    outside the project, or binary, and Cypress files (their `describe(` would
    pull in the Vitest/Jest ref). Deterministic: the result depends
    only on the file bytes and the index tokens. Empty dict when nothing matches.
    """
    by_ext = content_tokens_by_ext()
    if not by_ext:
        return {}
    rx = {t: _token_regex(t) for toks in by_ext.values() for t in toks}
    root = Path(project).resolve()
    hits: dict[str, list[str]] = {}
    # SCAN_FILES caps the JS/TS files and, separately, each stack shelf's files,
    # so touched .py files never push a .ts file out of the scan.
    groups = [SCAN_EXTS] + [STACK_EXTS[d] for d in STACK_SHELVES if d in STACK_EXTS]
    eligible: set[str] = set()
    for g in groups:
        eligible.update([x for x in sorted(files)
                         if Path(x).suffix.lower() in g & by_ext.keys()
                         and not is_cypress_file(x)][:SCAN_FILES])
    for f in sorted(eligible):
        try:
            p = (root / f).resolve()
            if root != p and root not in p.parents:
                continue
            if not p.is_file():
                continue
            with p.open("rb") as fh:
                raw = fh.read(SCAN_BYTES)
        except OSError:
            continue
        if b"\0" in raw[:1024]:
            continue
        text = raw.decode("utf-8", errors="ignore")
        found = [t for t in by_ext[Path(f).suffix.lower()] if rx[t].search(text)]
        if found:
            hits[f] = found
    return hits


def content_hit(row: dict, hits: dict | None) -> str | None:
    """`<token> in <path>` for the first content signal of `row` found, else None."""
    if not hits or not row["contents"]:
        return None
    for path in sorted(hits):
        for tok in row["contents"]:
            if tok in hits[path]:
                return f"`{tok}` in {path}"
    return None


def domain_refs_auto(domain: str, paths: list[str], prose: str,
                     hits: dict | None = None) -> list[str]:
    chosen = set()
    for row in index_rows(domain):
        hit = (any(pattern_matches(p, paths) for p in row["patterns"])
               or content_hit(row, hits) is not None
               or any(keyword_matches(k, prose) for k in row["keywords"]))
        if hit:
            chosen.update(row["refs"])
    if UNIT_TEST_REFS.get(domain) in chosen and cypress_only(paths, prose, hits):
        chosen.discard(UNIT_TEST_REFS[domain])
    return sorted(chosen)


# ----------------------------------------------------------------- skill list

def rel(domain: str, ref: str | None = None) -> str:
    base = shelf_base(domain)
    if ref is None:
        return f"{base}/SKILL.md"
    return f"{base}/refs/{ref}.md"


def skill_list_auto(routes: list[str], paths: list[str], prose: str,
                    p0: bool = True, hits: dict | None = None) -> list[str]:
    """Auto-mode list. p0=False drops global/SKILL.md (prose-without-flags
    explicit mode has no automatic P0)."""
    out = [rel("global")] if p0 else []
    domains = sorted({r.split(":", 1)[1] for r in routes if r.startswith("domain:")})
    concerns = {r.split(":", 1)[1] for r in routes if r.startswith("concern:")}
    for d in domains:
        concerns.update(core_concerns(d))
    out += [rel("global", c) for c in sorted(concerns)]
    for d in domains:
        out.append(rel(d))
        out += [rel(d, r) for r in sorted(set(domain_refs_auto(d, paths, prose, hits))
                                          | set(core_refs(d)))]
    return _dedupe(out)


def refs_by_files(domain: str, paths: list[str]) -> list[tuple[str, str, str]]:
    """(ref, pattern, file) for every ref whose _INDEX.md file pattern matches a path."""
    out, seen = [], set()
    for row in index_rows(domain):
        for pat in row["patterns"]:
            rx = glob_to_regex(pat)
            hit = next((p for p in paths if rx.match(p)
                        or ("/" not in pat and rx.match(p.rsplit("/", 1)[-1]))), None)
            if hit is None:
                continue
            for r in row["refs"]:
                if (r, pat) not in seen:
                    seen.add((r, pat))
                    out.append((r, pat, hit))
    return out


def patternless_refs(domain: str) -> list[str]:
    """Refs of the shelf that no `_INDEX.md` row ties to a file pattern or content signal."""
    patterned = {r for row in index_rows(domain) if row["patterns"] or row["contents"]
                 for r in row["refs"]}
    return [r for r in refs_of(domain) if r not in patterned]


def _explicit(flags: list[str], prose: str, paths: list[str], hits: dict | None = None):
    names = [f.lstrip("-") for f in flags]
    global_refs = refs_of("global")
    glob_part: list[str] = []
    dom: dict[str, dict] = {}
    for f in names:
        if f == "global":
            glob_part = [rel("global")] + [rel("global", r) for r in global_refs]
        elif ":" in f:
            d, r = f.split(":", 1)
            info = dom.setdefault(d, {"bare": False, "subs": set(), "all": False})
            if r == "all":
                info["all"] = True
            else:
                info["subs"].add(r)
        elif f in global_refs:
            if rel("global", f) not in glob_part:
                glob_part.append(rel("global", f))
        else:
            dom.setdefault(f, {"bare": False, "subs": set(), "all": False})["bare"] = True
    for d, shared in CO_SHELVES.items():
        if d in dom and shared not in dom and (dom[d]["bare"] or dom[d]["all"]):
            # `--ios --ios:testing` narrows the platform shelf: the shared shelf
            # then adds its SKILL.md floor only.
            dom[shared] = {"bare": dom[d]["bare"], "subs": set(), "all": dom[d]["all"],
                           "floor_only": bool(dom[d]["subs"]) and not dom[d]["all"]}
    out: list[str] = []
    fallback: list[str] = []
    skill = [p for p in glob_part if p.endswith("/SKILL.md")]
    out += skill + sorted(p for p in glob_part if p not in skill)
    for d in sorted(dom):
        info = dom[d]
        if info["all"]:
            out.append(rel(d))
            refs = refs_of(d)
        elif info["bare"]:
            out.append(rel(d))
            if info.get("floor_only"):
                refs = []
            elif info["subs"]:
                refs = sorted(info["subs"] | (set(domain_refs_auto(d, [], prose))
                                              if prose else set()))
            elif prose or paths:
                refs = sorted(set(domain_refs_auto(d, paths, prose, hits))
                              | set(patternless_refs(d)))
            else:
                refs = refs_of(d)               # no prose, no file signals
                fallback.append(d)
        else:
            refs = sorted(info["subs"])
        out += [rel(d, r) for r in refs]
    return _dedupe(out), fallback


def skill_list_explicit(flags: list[str], prose: str = "",
                        paths: list[str] | None = None,
                        hits: dict | None = None) -> list[str]:
    return _explicit(flags, prose, paths or [], hits)[0]


def explicit_fallbacks(flags: list[str], prose: str = "",
                       paths: list[str] | None = None,
                       hits: dict | None = None) -> list[str]:
    """Domains whose bare flag fell back to the full shelf (no prose, no files)."""
    return _explicit(flags, prose, paths or [], hits)[1]


def broad_routes(routes: list[str], domain_hints: list[str]) -> list[str]:
    """Greedy routing (protocol Step 2 sufficiency / corrupt cache): every
    concern ref plus every domain the signals point at, on top of `routes`."""
    extra = [f"concern:{c}" for c in refs_of("global")]
    extra += [f"domain:{d}" for d in domain_hints]
    return sorted(set(routes) | set(extra))


def index_paths(skills: list[str]) -> list[str]:
    """_INDEX.md files (relative to the cook root) of every shelf in `skills`."""
    out = []
    for s in skills:
        parts = s.split("/")
        if len(parts) >= 2 and parts[0] in ("standards", "stacks"):
            idx = f"{parts[0]}/{parts[1]}/_INDEX.md"
            if idx not in out and (COOK_ROOT / idx).exists():
                out.append(idx)
    return out


def _dedupe(items: list[str]) -> list[str]:
    seen, out = set(), []
    for i in items:
        if i not in seen:
            seen.add(i)
            out.append(i)
    return out


# -------------------------------------------------------------------- explain

def _split_skill(path: str):
    """<base>/<d>/SKILL.md -> (d, None); <base>/<d>/refs/<r>.md -> (d, r).
    <base> is standards or, for a stack shelf, stacks."""
    parts = path.split("/")
    if len(parts) == 3:
        return parts[1], None
    return parts[1], Path(parts[-1]).stem


def index_reasons(domain: str, ref: str, paths: list[str], prose: str,
                  bare: bool = False, hits: dict | None = None,
                  core: bool = False) -> list[str]:
    """Why a domain _INDEX.md row selects `ref`: the file pattern + file, or keyword."""
    out: list[str] = []
    if bare and ref in patternless_refs(domain):
        out.append("no file patterns: always loads")
    if core and ref in core_refs(domain):
        out.append("core ref of the shelf (_INDEX.md): loads whenever the domain routes in auto mode")
    for row in index_rows(domain):
        if ref not in row["refs"]:
            continue
        for pat in row["patterns"]:
            if pattern_matches(pat, paths):
                rx = glob_to_regex(pat)
                hit = next((p for p in paths if rx.match(p)
                            or ("/" not in pat and rx.match(p.rsplit("/", 1)[-1]))), "")
                out.append(f"file pattern `{pat}` matches {hit}")
        ch = content_hit(row, hits)
        if ch:
            out.append(f"content signal {ch}")
        for kw in row["keywords"]:
            if keyword_matches(kw, prose):
                out.append(f"keyword '{kw}' in the task text")
    return out


def _bare_drop_reason(domain: str, ref: str, has_prose: bool) -> str:
    """Why a bare domain flag left `ref` out. Bare flags load pattern-free refs, so a
    dropped ref always has a file pattern or content signal that did not match.
    With prose the keywords were checked as well, without prose they were not."""
    kinds = "file pattern"
    if any(ref in row["refs"] and row["contents"] for row in index_rows(domain)):
        kinds = "file pattern or content signal"
    if has_prose:
        return (f"no {kinds} matched the touched files and no keyword "
                f"of its _INDEX.md row occurs in the task text")
    return (f"no {kinds} matched the touched files "
            f"(bare flags without task text check no keywords)")


def _tags_for(matched: dict, route: str) -> list[str]:
    return [f"tag {t} (matched on '{m['matched_on']}')"
            for t, m in sorted(matched.items()) if route in m["routes_to"]]


def explain(skills: list[str], *, flags: list[str], text: str, paths: list[str],
            matched: dict, fallback: bool = False, hits: dict | None = None) -> dict:
    """Why each skill file loaded and why sibling candidates did not.

    Read-only: it never changes the skill list. `paths` and `text` must be the
    ones the skill list was derived from. `matched`
    is do_classify()["matched"] (empty for explicit flags). Returns
    {"loaded": [{path, why: [..]}], "dropped": [{path, why}]}.
    """
    names = [f.lstrip("-") for f in flags]
    subs: dict[str, set] = {}
    for f in names:
        if ":" in f:
            d, r = f.split(":", 1)
            subs.setdefault(d, set()).add(r)
    fb = explicit_fallbacks(flags, text, paths, hits) if names else []
    domains_in = sorted({_split_skill(s)[0] for s in skills} - {"global"})
    loaded, domains = [], []
    for s in skills:
        d, ref = _split_skill(s)
        if d not in domains:
            domains.append(d)
        why: list[str] = []
        if names:                                   # explicit flags
            if d == "global" and "global" in names:
                why.append("flag --global (whole global shelf)")
            elif d == "global":
                why.append(f"flag --{ref} (concern ref)")
            elif d not in names and f"{d}:all" not in names and not subs.get(d):
                by = sorted(x for x, sh in CO_SHELVES.items() if sh == d and
                            (x in names or f"{x}:all" in names))
                why.append(f"shared shelf co-loaded by flag --{'/--'.join(by)}"
                           + ("" if ref is None else
                              " (" + "; ".join(index_reasons(d, ref, paths, text, bare=True,
                                                            hits=hits) or ["full shelf"]) + ")"))
            elif ref is None:
                why.append(f"flag --{d} (shelf floor)")
            else:
                if ref in subs.get(d, ()):
                    why.append(f"flag --{d}:{ref}")
                if f"{d}:all" in names:
                    why.append(f"flag --{d}:all (full shelf)")
                elif d in names and d in fb:
                    why.append(f"flag --{d} alone (full shelf): no file signals "
                               f"(fallback_reason no_file_signals)")
                elif d in names:
                    why += index_reasons(d, ref, paths if not subs.get(d) else [], text,
                                         bare=not subs.get(d),
                                         hits=hits if not subs.get(d) else None)
        else:                                       # routed (auto or prose)
            if d == "global" and ref is None:
                why.append("P0: global SKILL.md loads on every auto run")
            elif d == "global":
                why += _tags_for(matched, f"concern:{ref}")
                why += [f"core ref of the {x} shelf (its _INDEX.md lists global/{ref}): "
                        f"loads whenever {x} routes in auto mode"
                        for x in domains_in if ref in core_concerns(x)]
                if not why and fallback:
                    why.append("broad fallback: no domain resolved, every concern loads")
            elif ref is None:
                why += _tags_for(matched, f"domain:{d}")
                if not why and fallback:
                    why.append("broad fallback: domain named by a signal hint")
            else:
                why += index_reasons(d, ref, paths, text, hits=hits, core=True)
        if not why:
            why.append("kept from the cached routing entry (not re-derived)")
        loaded.append({"path": s, "why": why})
    have = set(skills)
    dropped = []
    for d in domains:
        for r in refs_of(d):
            p = rel(d, r)
            if p in have:
                continue
            if names:
                if subs.get(d):
                    why = f"shelf suppressed: only the named --{d}:<ref> flags load"
                elif d not in names and any(sh == d and x in names and subs.get(x)
                                            for x, sh in CO_SHELVES.items()):
                    why = ("shared shelf loads its SKILL.md floor only: the platform "
                           "flag is narrowed by --<platform>:<ref> flags")
                elif d in names or any(sh == d and x in names for x, sh in CO_SHELVES.items()):
                    why = _bare_drop_reason(d, r, bool(text))
                else:
                    why = "no flag names it"
            elif d == "global":
                why = (f"no concern:{r} route, and no loaded shelf lists global/{r} "
                       f"as a core ref")
            else:
                why = ("a Cypress task: this ref covers other test runners"
                       if UNIT_TEST_REFS.get(d) == r and cypress_only(paths, text, hits) else
                       "no _INDEX.md file pattern or keyword matched"
                       if any(r in row["refs"] for row in index_rows(d))
                       else "no _INDEX.md row names this ref")
            dropped.append({"path": p, "why": why})
    return {"loaded": loaded, "dropped": dropped}
