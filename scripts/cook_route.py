#!/usr/bin/env python3
"""cook routing: derive the skill list from routes (auto) or flags (explicit).

One implementation shared by the product (scripts/cook_run.py) and the gate
(tests/routing_parity.py). Stdlib only. No I/O besides reading standards/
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
SCAN_EXTS = {".ts", ".tsx", ".js", ".jsx", ".mjs", ".cjs", ".mts", ".cts", ".vue"}

COOK_ROOT = Path(__file__).resolve().parent.parent

# v1.12.0: domains read from stacks/<d>/ when standards/<d>/ is missing. An
# explicit allow-list: a stack folder alone (stacks/web/) never routes.
STACK_SHELVES = ("python", "go")
# Source files whose content a stack shelf's `content:` signals are matched in.
STACK_EXTS = {"python": {".py", ".pyi"}, "go": {".go"}}
# The bash shelf's signals are matched here only; "" is a file with no extension.
SHELL_EXTS = {".sh", ".bash", ".bats", ""}
# Shelves whose `content:` signals are matched in their own files, not in SCAN_EXTS.
SHELF_EXTS = {"bash": SHELL_EXTS, "rust": {".rs"}, "kotlin": {".kt", ".kts"},
              "android": {".kt", ".kts", ".java", ".gradle", ".xml"}}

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


# ------------------------------------------------- Vue, Electron, Tauri files

# v1.14.0: a repository's framework says little about one file. A Vue project uses
# Vite and .tsx too, and an Electron or Tauri app often has a React UI beside
# files that React rules do not fit. So each touched file is judged by its own
# package, imports and folder.
SCRIPT_EXTS = {".ts", ".tsx", ".js", ".jsx", ".mjs", ".cjs", ".mts", ".cts"}
VUE_IMPORT_RE = re.compile(r"""\bfrom\s*["'](?:vue|pinia|vue-router|@vue/test-utils)["']""")
VUE_TS_RE = re.compile(r"""<script\b[^>]*\blang=["']tsx?["']""")
ELECTRON_IMPORT_RE = re.compile(
    r"""(?:\bfrom\s*|\bimport\s*\(?\s*|\brequire\(\s*)["']electron(?:/(?:main|renderer|common|utility))?["']""")
ELECTRON_CONFIG_RE = re.compile(r"^(?:electron-builder\.[a-z0-9]+|forge\.config\.[cm]?[jt]s|electron\.vite\.config\.[cm]?[jt]s)$")
ELECTRON_DIR_RE = re.compile(r"^(?:main|main-process|preload|electron|electron[-_](?:main|preload|browser))$")
TAURI_CONFIG_RE = re.compile(r"^tauri(?:\.[a-z0-9-]+)*\.(?:toml|json5?)$")
TAURI_CONFIGS = ("tauri.conf.json", "tauri.conf.json5", "Tauri.toml")
TAURI_CARGO_RE = re.compile(r"(?m)^(?:tauri\s*=|\[(?:[\w.()'\"-]+\.)?dependencies\.tauri\])")
REACT_DEPS = {"react", "next", "preact"}
# v1.15.3, from a trial on real apps. A type borrowed from Electron does not make a
# UI file part of the desktop side.
ELECTRON_TYPE_IMPORT_RE = re.compile(
    r"""\bimport\s+(?:type\b[^;"']*|\{\s*(?:type\s+[^,{}]+,?\s*)+\})\s*from\s*["']electron(?:/[a-z]+)?["']""")
# Languages web rules never fit, even in a repository whose package.json has React.
OTHER_LANG_EXTS = {".rs", ".go", ".py", ".pyi", ".rb", ".php", ".java", ".kt", ".kts", ".gradle", ".swift", ".dart",
                   ".cs", ".c", ".h", ".cc", ".cpp", ".hpp", ".m", ".mm",
                   ".sh", ".bash", ".bats", ".zsh", ".fish", ".ps1"}


def _read_package(d: Path) -> dict:
    try:
        pkg = json.loads(_read_small(d / "package.json") or "{}")
    except ValueError:
        return {}
    return pkg if isinstance(pkg, dict) else {}


def _package_deps(d: Path) -> dict:
    """{name: version} of every dependency kind in `d`/package.json."""
    out: dict = {}
    pkg = _read_package(d)
    for key in ("peerDependencies", "optionalDependencies", "devDependencies", "dependencies"):
        if isinstance(pkg.get(key), dict):
            out.update(pkg[key])
    return out


def _up_to_root(root: Path, full: Path):
    """Folders from the one holding `full` up to `root`; none for a file outside it."""
    for d in full.parents if root in full.parents else ():
        yield d
        if d == root:
            return


def _ui_deps(root: Path, full: Path) -> dict:
    """Dependencies of the nearest package.json that names React, Vue or Solid."""
    for d in _up_to_root(root, full):
        deps = _package_deps(d)
        if deps.keys() & (REACT_DEPS | {"vue", "nuxt", "solid-js"}):
            return deps
    return {}


def _vue_only(deps: dict) -> bool:
    return bool(deps.keys() & {"vue", "nuxt"}) and not deps.keys() & REACT_DEPS


def _is_vue2(deps: dict) -> bool:
    if "vue" not in deps:
        return False
    major = re.search(r"\d+", str(deps["vue"]))
    return major is not None and major.group() == "2"


def in_vue_package(project, f: str) -> bool:
    """True when the file's package uses Vue and not React."""
    root = Path(project).resolve()
    return _vue_only(_ui_deps(root, (root / f).resolve()))


def is_vue_file(project, f: str) -> bool:
    """A Vue 3 file: `.vue`, JSX in a Vue-only package, or a script that imports Vue,
    Pinia or Vue Router. False in a Vue 2 package, which the Vue shelf does not cover."""
    root = Path(project).resolve()
    full, ext = (root / f).resolve(), Path(f).suffix.lower()
    if ext != ".vue" and ext not in SCRIPT_EXTS or is_cypress_file(f):
        return False
    deps = _ui_deps(root, full)
    if _is_vue2(deps):
        return False
    if ext == ".vue" or (ext in (".tsx", ".jsx") and _vue_only(deps)):
        return True
    return root in full.parents and VUE_IMPORT_RE.search(_read_small(full)) is not None


def vue_uses_typescript(project, f: str) -> bool:
    root = Path(project).resolve()
    full = (root / f).resolve()
    return (Path(f).suffix.lower() == ".vue" and root in full.parents
            and VUE_TS_RE.search(_read_small(full)) is not None)


def is_electron_file(project, f: str) -> bool:
    """Packaging config, a script that imports `electron`, or a script in a main,
    preload or electron folder of a package that depends on `electron` itself
    (never a name that only starts with it, such as electron-to-chromium). An
    `x.main.ts` name in such a package counts like the folder; `x.preload.ts` does not (Signal gives
    that name to UI state too)."""
    p = Path(f)
    if ELECTRON_CONFIG_RE.match(p.name.lower()):
        return True
    if p.suffix.lower() not in SCRIPT_EXTS or UNIT_TEST_FILE_RE.search(f) or is_cypress_file(f):
        return False
    root = Path(project).resolve()
    full = (root / f).resolve()
    if root not in full.parents:
        return False
    ui = "renderer" in p.parts or p.suffix.lower() in (".tsx", ".jsx")
    text = _read_small(full)
    if ELECTRON_IMPORT_RE.search(ELECTRON_TYPE_IMPORT_RE.sub("", text) if ui else text):
        return True
    if "renderer" in p.parts or not (p.stem.lower() == "preload"
                                     or p.stem.lower().endswith(".main")
                                     or any(ELECTRON_DIR_RE.match(x.lower()) for x in p.parts[:-1])):
        return False
    # Some apps keep the dependency only in the repository's root package.json.
    return any("electron" in _package_deps(d) for d in _up_to_root(root, full))


def is_tauri_file(project, f: str) -> bool:
    """A Tauri config, or Rust code, Cargo.toml or a capability or permission file of
    the crate that holds one. Frontend files do not count."""
    p = Path(f)
    if TAURI_CONFIG_RE.match(p.name.lower()):
        return True
    rust = p.suffix.lower() == ".rs" or p.name == "Cargo.toml"
    access = p.suffix.lower() in (".json", ".json5", ".toml") and {"capabilities", "permissions"} & set(p.parts[:-1])
    if not (rust or access):
        return False
    root = Path(project).resolve()
    for d in _up_to_root(root, (root / f).resolve()):
        if any((d / c).is_file() for c in TAURI_CONFIGS):
            return True
        if (d / "Cargo.toml").is_file():
            return TAURI_CARGO_RE.search(_read_small(d / "Cargo.toml")) is not None
    return False


def app_domains(project, files: list[str]) -> list[str]:
    """`vue`, `electron` and `tauri` hints for the touched files."""
    some = sorted(files)[:SCAN_FILES]
    return [d for d, test in (("electron", is_electron_file), ("tauri", is_tauri_file), ("vue", is_vue_file))
            if any(test(project, f) for f in some)]


def other_language(f: str) -> bool:
    """Source of a language web rules do not cover, or Rust's Cargo.toml."""
    return Path(f).suffix.lower() in OTHER_LANG_EXTS or Path(f).name == "Cargo.toml"


SHELL_LINE_RE = re.compile(r"\A#!\s*\S*/(?:env\s+(?:-\S+\s+)*)?(\w+)")


def is_shell_file(project, f: str) -> bool:
    """A Bash or sh script: by extension, by its first line when it has none, or a
    Husky hook. A first line naming another shell (zsh, fish) rules it out."""
    p = Path(f)
    ext = p.suffix.lower()
    if ext not in SHELL_EXTS or p.name.startswith("."):
        return False
    root = Path(project).resolve()
    full = (root / f).resolve()
    first = ""
    if root in full.parents:
        try:
            with full.open("rb") as fh:
                first = fh.read(128).decode("utf-8", errors="ignore")
        except OSError:
            pass
    m = SHELL_LINE_RE.match(first)
    if m:
        return m.group(1) in ("sh", "bash", "dash", "ash", "bats")
    return bool(ext) or p.parent.name == ".husky"


KOTLIN_BUILD_FILES = {"build.gradle", "settings.gradle", "libs.versions.toml"}


def is_kotlin_file(project, f: str) -> bool:
    """A .kt file, or a .kts script, Gradle build file or version catalog that names
    Kotlin. A Gradle build alone says nothing: many are Java only."""
    p = Path(f)
    ext = p.suffix.lower()
    if ext == ".kt":
        return True
    if ext != ".kts" and p.name.lower() not in KOTLIN_BUILD_FILES:
        return False
    root = Path(project).resolve()
    full = (root / f).resolve()
    return root in full.parents and "kotlin" in _read_small(full).lower()


ANDROID_PLUGIN_RE = re.compile(r"\bcom\.android\.(?:application|library|dynamic-feature|test|kotlin|tools\.build:gradle)\b"
                               r"|\blibs\.plugins\.android\b|(?m:^\s*android\s*\{)")
ANDROID_IMPORT_RE = re.compile(r"(?m)^\s*import\s+androidx?\.")
ANDROID_RES_RE = re.compile(r"(?:^|/)res/(?:values|layout|xml|drawable|navigation|menu|mipmap)[^/]*/[^/]+\.xml$")
SHARED_SOURCE_RE = re.compile(r"(?:^|/)src/(?!android)\w+(?:Main|Test)/")


def is_android_file(project, f: str) -> bool:
    """A native Android file: the manifest, a resource, R8 rules, code that imports
    Android, or Kotlin or Java in a module that uses the Android Gradle plugin."""
    p = Path(f)
    name, ext = p.name.lower(), p.suffix.lower()
    if name in ("androidmanifest.xml", "proguard-rules.pro", "consumer-rules.pro") or ext == ".keep" and p.parent.name == "keepRules" \
            or ANDROID_RES_RE.search(f):
        return True
    build = ext in (".gradle", ".kts") or name == "libs.versions.toml"
    if not build and ext not in (".kt", ".java"):
        return False
    root = Path(project).resolve()
    full = (root / f).resolve()
    if root not in full.parents:
        return False
    folders = list(_up_to_root(root, full))
    if build:
        # android/ inside a Flutter or React Native app belongs to that framework.
        if any(d.name == "android" and any((d.parent / m).is_file() for m in ("pubspec.yaml", "package.json"))
               for d in folders if d != root):
            return False
        return ANDROID_PLUGIN_RE.search(_read_small(full)) is not None
    if ANDROID_IMPORT_RE.search(_read_small(full)):
        return True
    if SHARED_SOURCE_RE.search(f):
        return False
    for d in folders:
        for m in ("build.gradle.kts", "build.gradle"):
            if (d / m).is_file():
                return ANDROID_PLUGIN_RE.search(_read_small(d / m)) is not None
    return False


def without_next(project, f: str) -> bool:
    """True when the file's packages are known and none of them uses Next.js, so an
    `app/` or `pages/` folder is just a folder. False without a package.json."""
    root = Path(project).resolve()
    known = False
    for d in _up_to_root(root, (root / f).resolve()):
        if any(d.glob("next.config.*")) or "next" in _package_deps(d):
            return False
        known = known or (d / "package.json").is_file()
    return known


def _solid_only(project, f: str) -> bool:
    root = Path(project).resolve()
    deps = _ui_deps(root, (root / f).resolve())
    return "solid-js" in deps and not deps.keys() & REACT_DEPS


def not_react_file(project, f: str) -> bool:
    """A file React and Next.js rules do not fit, whatever else the repository holds."""
    if other_language(f) or is_shell_file(project, f) or _solid_only(project, f):
        return True
    if in_vue_package(project, f) or is_tauri_file(project, f):
        return True
    return Path(f).suffix.lower() not in (".tsx", ".jsx") and is_electron_file(project, f)


def skip_tags(project, files: list[str]) -> list[str]:
    """Tags the touched files rule out, although the repository's frameworks or an
    everyday word ("props", "vite") would match them: React and Next.js when no file is
    React's, TypeScript when every file is Tauri's Rust side, Vue in a Vue 2 project.
    v1.15.3: TypeScript and Node.js when every file is in another language; Electron or
    Tauri when only a folder name says so (`apps/tauri/src/App.tsx`)."""
    some = sorted(files)[:SCAN_FILES]
    out = set()
    root = Path(project).resolve()
    if all(not_react_file(project, f) for f in some) if some else _vue_only(_package_deps(root)):
        out |= {"react", "nextjs"}
    if some and all(is_tauri_file(project, f) for f in some):
        out.add("typescript")
    if some and all(other_language(f) or is_shell_file(project, f) for f in some):
        out |= {"typescript", "nodejs"}
    if some and all(Path(f).suffix.lower() in SCRIPT_EXTS | {".vue", ".svelte"} for f in some):
        for tag, test in (("electron", is_electron_file), ("tauri", is_tauri_file)):
            if any(tag in Path(f.lower()).parts for f in some) and not any(test(project, f) for f in some):
                out.add(tag)
    if some and any(Path(f).suffix.lower() in SHELL_EXTS - {""} for f in some) and not any(
            is_shell_file(project, f) for f in some):
        out.add("shell-script")             # a .sh file whose first line says zsh
    decks = [_ui_deps(root, (root / f).resolve()) for f in some] or [_package_deps(root)]
    if any(map(_is_vue2, decks)) and not any(d.keys() & {"vue", "nuxt"} and not _is_vue2(d) for d in decks):
        out.add("vue")
    return sorted(out)


# ---------------------------------------------- feature flags, event tracking

# v1.15.0: "flag" and "event" say nothing on their own (a command option is a flag,
# a click is an event), so a touched file counts only when it imports a flag or
# analytics SDK, or calls something that belongs to one.
SDK_EXTS = SCRIPT_EXTS | {".vue", ".py", ".dart", ".swift", ".go"}
_FLAG_SDKS = (r"@?launchdarkly|ldclient|@?openfeature|open-feature/|flags/(?:next|sveltekit|react)|@flags-sdk/|@vercel/flags"
              r"|@?unleash|@?growthbook|@?statsig|@splitsoftware/|splitio|@?flagsmith|@?configcat|@?optimizely"
              r"|@amplitude/experiment|amplitude_?experiment|firebase/remote-config"
              r"|@react-native-firebase/remote-config|firebase_?remote_?config")
_TRACKING_SDKS = (r"@?posthog|@amplitude/(?!experiment)|amplitude(?!_?experiment)|@?mixpanel"
                  r"|@segment/|analytics-node|segment\.analytics|segmentio/analytics-go|react-ga4|firebase/analytics"
                  r"|@react-native-firebase/analytics|firebase_?analytics|@snowplow/|@?rudder")


def _sdk_regex(names: str, calls: str) -> re.Pattern:
    """An import of one of `names` (JS, Dart, Go; then Python, Swift) or one of `calls`.
    `import amplitude from "./audio"` is a local file, so a quoted source decides."""
    return re.compile(
        r"""(?i:(?:\bfrom\s*|\bimport\s*\(?\s*|\brequire\(\s*)["'](?:package:)?(?:""" + names + r"""))"""
        r"""|(?im:^\s*(?:import\s+)?(?:\w+\s+)?"github\.com/(?:[\w.-]+/)?(?:""" + names + r"""))"""
        r"""|(?im:^[ \t]*(?:from|import)[ \t]+(?:""" + names + r""")\w*(?![\w-])(?![^\n]*\bfrom\s*["']))"""
        r"""|(?<![A-Za-z0-9_])(?:""" + calls + r""")""")


SDK_CONCERNS = {
    "feature-flags": _sdk_regex(_FLAG_SDKS, r"useFeatureFlag\w*\(|isFeatureEnabled\(|getFeatureFlag\w*\("
                                            r"|feature_enabled\(|get_feature_flag\w*\("),
    "event-tracking": _sdk_regex(_TRACKING_SDKS, r"gtag\(|dataLayer\.push\(|posthog\.(?:capture|identify|init)\("
                                                 r"|(?:mixpanel|amplitude|analytics)\.(?:track|identify|logEvent)\("),
    # v1.16.0: verifying a webhook, whatever the file is called.
    "integrations": re.compile(r"webhooks?\.(?:constructEvent|construct_event|unwrap)\w*\(|\bfrom\s*[\"'](?:svix|standardwebhooks)[\"']"
                               r"|(?i:x-hub-signature|stripe-signature|x-shopify-hmac|x-slack-signature)"),
}


def sdk_concerns(project, files: list[str]) -> list[str]:
    """Concerns whose SDK a touched source file uses. Reads at most SCAN_FILES files;
    never a manifest, whose dependency list says nothing about the task."""
    root = Path(project).resolve()
    found: set = set()
    for f in [x for x in sorted(files) if Path(x).suffix.lower() in SDK_EXTS][:SCAN_FILES]:
        full = (root / f).resolve()
        if root not in full.parents:
            continue
        text = _read_small(full)
        found.update(c for c, rx in SDK_CONCERNS.items() if c not in found and rx.search(text))
        if len(found) == len(SDK_CONCERNS):
            break
    return sorted(found)


# ----------------------------------------------------------------- web APIs

# v1.16.0: "route", "controller" and "retry" are everyday words (page routes, Flutter
# controllers, test retries), so prose needs a precise shape and a folder needs a server
# framework in its package. Phrases that are safe alone live in the vocabulary.
_HTTP_VERB_RE = re.compile(r"(?<![A-Za-z0-9_])(?:GET|POST|PUT|PATCH|DELETE)\s+[`\"']?/[\w:{\[]")
_API_PROSE_RE = re.compile(
    r"\bdeprecat\w*\s+(?:the\s+)?v\d+\b|\bv\d+\s+routes?\b"
    r"|\bcontroller\s+(?:that|which)\s+(?:returns?|accepts?|creates?|updates?|deletes?|lists?|serves?)\b", re.I)
_IDEMPOTENT_RE = re.compile(r"\bidempoten(?:t|cy|tly)\b", re.I)
_NOT_HTTP_RE = re.compile(r"\b(?:scripts?|migrations?|seeds?|seeding|jobs?|terraform|ansible|playbooks?|install\w*"
                          r"|deploy\w*|consumers?|commands?|makefile|backfills?)\b", re.I)
_RETRY_RE = re.compile(r"\b(?:retry|retries|retrying|back-?off)\b", re.I)
_REMOTE_RE = re.compile(r"\b(?:apis?|https?|requests?|fetch|webhooks?|third[- ]party|429)\b", re.I)
_MOBILE = {"flutter", "ios", "macos"}
SERVER_DEPS = {"express", "fastify", "hono", "koa", "@hapi/hapi", "elysia", "@nestjs/core", "@trpc/server"}
_API_DESC_RE = re.compile(r"^(?:openapi|swagger)(?:[.-][\w.-]+)?\.(?:ya?ml|json)$")
_WEBHOOK_PATH_RE = re.compile(r"(?:^|/)[\w.-]*webhooks?(?=[/.\-_]|$)")
_ROUTE_PATH_RE = re.compile(r"(?:^|/)(?:routes|routers|controllers)/|\.(?:route|routes|router|controller)\.[cm]?[jt]s$")
_NODE_SERVER_RE = re.compile(r"""(?:\bfrom\s*|\brequire\(\s*)["'](?:express|fastify|@nestjs/[\w./-]+)["']""")
# Refs whose content signal loads them without their shelf: Hono runs on Workers and
# tRPC inside Next.js, where the framework rules apply and the Node.js rules do not.
LONE_REFS = {"nodejs": ("api",)}


def api_prose(prose: str, frameworks: list[str]) -> list[str]:
    """Concerns a task's wording asks for, beyond the vocabulary's fixed phrases."""
    out = set()
    if (_HTTP_VERB_RE.search(prose)
            or (_API_PROSE_RE.search(prose) and not _MOBILE & set(frameworks))
            or (_IDEMPOTENT_RE.search(prose) and not _NOT_HTTP_RE.search(prose))):
        out.add("api-design")
    if _RETRY_RE.search(prose) and _REMOTE_RE.search(prose):
        out.add("integrations")
    return sorted(out)


def api_concerns(project, files: list[str]) -> list[str]:
    """`api-design` and `integrations` from file names: an API description, a webhook
    path, or a route or controller file in a package that has a server framework."""
    root = Path(project).resolve()
    out = set()
    for f in sorted(files)[:SCAN_FILES]:
        low = f.lower()
        if _API_DESC_RE.match(low.rsplit("/", 1)[-1]):
            out.add("api-design")
        if _WEBHOOK_PATH_RE.search(low) and Path(low).suffix in SDK_EXTS - {".tsx", ".jsx", ".vue", ".dart", ".swift"}:
            out.add("integrations")
        if Path(low).suffix in SCRIPT_EXTS - {".tsx", ".jsx"} and _ROUTE_PATH_RE.search(low):
            if any(SERVER_DEPS & set(_package_deps(d)) for d in _up_to_root(root, (root / f).resolve())):
                out.add("api-design")
    return sorted(out)


def imports_node_server(project, f: str) -> bool:
    """True when a script file imports Express, Fastify or NestJS, which run on Node.js."""
    root = Path(project).resolve()
    full = (root / f).resolve()
    return (Path(f).suffix.lower() in SCRIPT_EXTS and root in full.parents
            and _NODE_SERVER_RE.search(_read_small(full)) is not None)


# ------------------------------------------------------------ database engine

# v1.14.0: database/SKILL.md holds rules true for every engine; each engine has its
# own ref. The task's evidence picks the engine files; with none, no engine file loads.
ENGINE_PROSE = {
    "postgres": r"postgres(?:ql)?|psql|plpgsql|pgbouncer|supabase",
    "mysql": r"mysql2?|mariadb|innodb",
    "sqlite": r"sqlite3?|better-sqlite3|libsql|cloudflare d1|d1 (?:database|migration)s?",
}
ENGINE_SQL = {
    "postgres": r"timestamptz|bigserial|serial|plpgsql|concurrently|as\s+identity|row\s+level\s+security"
                r"|create\s+(?:extension|policy)|gen_random_uuid|uuidv7|using\s+(?:gin|gist|brin)|jsonb",
    "mysql": r"engine\s*=\s*innodb|auto_increment|utf8mb4",
    "sqlite": r"autoincrement|pragma\s+\w+|without\s+rowid",
}
# Words only one engine uses. Weaker than a config, so they are asked last.
ENGINE_HINTS = {
    "postgres": r"supavisor|pgvector|pg_trgm|timestamptz|jsonb|ilike|RLS|row[- ]level security|concurrently",
    "mysql": r"utf8mb4|gh-ost|pt-online-schema-change",
    "sqlite": r"PRAGMA|wal mode|litestream",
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
# Connection URLs in example env files (never a real .env) and container images.
ENV_EXAMPLES = (".env.example", ".env.sample", ".env.template", ".env.dist", "example.env")
ENGINE_URL_RE = re.compile(r"(?mi)^[^#\n]*?\b(postgres(?:ql)?|cockroachdb|mysql2?|mariadb|sqlite|libsql)(?:\+\w+)?:/(?!/+:memory:)")
COMPOSE_FILES = ("compose.yaml", "compose.yml", "docker-compose.yaml", "docker-compose.yml")
ENGINE_IMAGE_RE = re.compile(r"""(?m)^\s*image:\s*["']?(?:[\w.-]+/)*(postgres|postgis|pgvector|timescaledb|cockroach|mysql|mariadb|percona)[\w-]*(?=[:@"'\s]|$)""")
ENGINE_ALIASES = {"postgresql": "postgres", "cockroachdb": "postgres", "postgis": "postgres", "pgvector": "postgres",
                  "timescaledb": "postgres", "cockroach": "postgres", "mysql2": "mysql", "mariadb": "mysql",
                  "percona": "mysql", "libsql": "sqlite"}
# Touched files that belong to one engine only.
ENGINE_FILES = {".squawk.toml": "postgres", "postgresql.conf": "postgres", "pg_hba.conf": "postgres", "my.cnf": "mysql"}
ENGINE_FILE_EXTS = {".sqlite": "sqlite", ".sqlite3": "sqlite"}
# The refs that hold for one engine only; the first one loads on every task of that engine.
ENGINE_REFS = {"postgres": ("postgresql", "tooling"), "mysql": ("mysql",), "sqlite": ("sqlite",)}
ENGINE_NAMES = {"postgres": "PostgreSQL", "mysql": "MySQL or MariaDB", "sqlite": "SQLite"}
# Redis rules share database/SKILL.md: a task about Redis alone needs no engine file.
REDIS_RE = re.compile(r"(?<![A-Za-z0-9_])(?:redis|valkey|ioredis|ttl|eviction)(?![A-Za-z0-9_])", re.I)
SQL_PROSE_RE = re.compile(r"(?<![A-Za-z0-9_])(?:sql|database|db|prisma|drizzle|typeorm|migrations?|quer(?:y|ies)|tables?"
                          r"|index(?:es)?|schemas?|columns?|transactions?|rows?)(?![A-Za-z0-9_])", re.I)


D1_BINDING_RE = re.compile(r'''(?m)^\s*(?:\[\[(?:env\.[\w-]+\.)?d1_databases\]\]|"d1_databases"\s*:|[^/\n]*\bbindings\.d1\()''')


def _engines_in(text: str, table: dict) -> set:
    return {e for e, pat in table.items()
            if re.search(r"(?<![A-Za-z0-9_])(?:" + pat + r")(?![A-Za-z0-9_])", text, re.I)}


def _read_small(p: Path) -> str:
    try:
        with p.open("rb") as fh:
            return fh.read(SCAN_BYTES).decode("utf-8", errors="ignore")
    except OSError:
        return ""


def _folder_engines(d: Path) -> set:
    """Engines a project folder declares. The first kind of evidence that says anything
    decides: ORM or tool config, connection URL, container image, then driver packages."""
    found = set()
    for f in [d / "prisma" / "schema.prisma", d / "schema.prisma",
              *sorted((d / "prisma" / "schema").glob("*.prisma")),
              d / "prisma" / "migrations" / "migration_lock.toml"]:
        found |= {ENGINE_ORM[v] for v in re.findall(r'(?m)^\s*provider\s*=\s*"([^"]+)"', _read_small(f))
                  if v in ENGINE_ORM}
    for f in sorted(d.glob("drizzle.config.*")):
        found |= {ENGINE_ORM[v] for v in re.findall(r"""dialect\s*:\s*["']([^"']+)["']""", _read_small(f))
                  if v in ENGINE_ORM}
    if (d / "supabase" / "config.toml").is_file() or (d / ".squawk.toml").is_file():
        found.add("postgres")
    if found:
        return found
    for names, rx in ((ENV_EXAMPLES, ENGINE_URL_RE), (COMPOSE_FILES, ENGINE_IMAGE_RE)):
        for n in names:
            found |= {ENGINE_ALIASES.get(v.lower(), v.lower()) for v in rx.findall(_read_small(d / n))}
        if found:
            return found
    names, dev = set(), set()
    pkg = _read_package(d)
    for key in ("dependencies", "devDependencies", "peerDependencies", "optionalDependencies"):
        if isinstance(pkg.get(key), dict):
            (dev if key == "devDependencies" else names).update(pkg[key])
    # SQLite as a dev dependency is usually a test stand-in for the real database.
    names |= dev - ENGINE_DEPS["sqlite"]
    for f in [d / "pyproject.toml", *sorted(d.glob("requirements*.txt"))]:
        names |= {n.lower() for n in re.findall(r"""(?m)(?:^|["'])\s*([A-Za-z][A-Za-z0-9_-]*)""", _read_small(f))}
    names |= {re.sub(r"/v\d+$", "", n) for n in re.findall(r"(?m)^\s*(?:require\s+)?(\S+/\S+)\s+v\d", _read_small(d / "go.mod"))}
    found = {e for e, deps in ENGINE_DEPS.items() if deps & names}
    # Cloudflare D1 is SQLite (v1.13.0). Starter configs carry it commented out.
    if any(D1_BINDING_RE.search(_read_small(d / c)) for c in CLOUDFLARE_CONFIGS):
        found.add("sqlite")
    return found


def _project_folders(root: Path) -> list[Path]:
    """Top-level folders and those one level inside apps/, packages/ and services/."""
    def kids(d: Path) -> list[Path]:
        try:
            return sorted(p for p in d.iterdir() if p.is_dir() and not p.is_symlink()
                          and not p.name.startswith(".") and p.name not in ("node_modules", "vendor", "dist", "build"))
        except OSError:
            return []
    top = kids(root)
    return (top + [k for d in top if d.name in ("apps", "packages", "services") for k in kids(d)])[:60]


def db_engines(project, files: list[str], text: str) -> set:
    """The database engines the evidence names: a subset of {postgres, mysql, sqlite},
    empty when nothing names one. The first source that says anything decides: task
    text, touched files, the nearest folder of each touched file that declares an
    engine, the project's other folders when they agree, then words only one engine uses."""
    found = _engines_in(text or "", ENGINE_PROSE)
    if found or project is None:
        return found or _engines_in(text or "", ENGINE_HINTS)
    root = Path(project).resolve()
    inside = [p for p in ((root / f).resolve() for f in sorted(files)[:SCAN_FILES])
              if root in p.parents]
    for p in inside:
        own = ENGINE_FILES.get(p.name.lower()) or ENGINE_FILE_EXTS.get(p.suffix.lower())
        if own:
            found.add(own)
        elif p.suffix.lower() == ".sql":
            found |= _engines_in(_read_small(p), ENGINE_SQL)
    if found:
        return found
    seen: dict[Path, set] = {}
    for start in {p.parent for p in inside} or {root}:
        for d in [start, *start.parents]:
            if d not in seen:
                seen[d] = _folder_engines(d)
            if seen[d]:
                found |= seen[d]
                break
            if d == root:
                break
    if not found:
        # Folders the task does not touch count only when they agree on one engine.
        others = set().union(*map(_folder_engines, _project_folders(root)))
        found = others if len(others) == 1 else set()
    return found or _engines_in(text or "", ENGINE_HINTS)


def redis_only(skills: list[str], text: str) -> bool:
    """A task about Redis alone: it names Redis, no SQL word, and selected no database ref."""
    return (REDIS_RE.search(text or "") is not None and SQL_PROSE_RE.search(text or "") is None
            and not any(s.startswith(shelf_base("database") + "/refs/") for s in skills))


def fit_engine_files(skills: list[str], engines: set, add: bool = True, drop: bool = True) -> list[str]:
    """`skills` with the engine files of `engines` added and those of other engines
    left out. Unchanged when the task loads no database file."""
    base = shelf_base("database") + "/"
    mine = [s for s in skills if s.startswith(base)]
    if not mine:
        return list(skills)
    refs = {s for s in mine if s != rel("database")}
    if drop:
        refs -= {rel("database", r) for e, names in ENGINE_REFS.items() if e not in engines for r in names}
    if add:
        refs |= {rel("database", ENGINE_REFS[e][0]) for e in engines}
    fitted = [s for s in mine if s == rel("database")] + sorted(refs)
    at = skills.index(mine[0])
    return [s for s in skills[:at]] + fitted + [s for s in skills[at:] if not s.startswith(base)]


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
        exts = (STACK_EXTS.get(d, set()) if is_stack_shelf(d)
                else SHELF_EXTS.get(d, SCAN_EXTS))
        for e in exts:
            out.setdefault(e, set()).update(toks)
    return {e: sorted(t) for e, t in out.items()}


def content_tokens() -> list[str]:
    """Every `content:` token of every shelf index, sorted and unique."""
    return sorted({t for toks in content_tokens_by_ext().values() for t in toks})


def scan_contents(project: Path, files: list[str]) -> dict[str, list[str]]:
    """{path: [tokens]} for touched files that contain an index content signal.

    Reads at most SCAN_FILES source files per group (SCAN_EXTS: ts, tsx, js, jsx, mjs, cjs,
    mts, cts, vue, plus each stack shelf's STACK_EXTS such as py, pyi; never manifests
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
    groups = [SCAN_EXTS] + [STACK_EXTS[d] for d in STACK_SHELVES if d in STACK_EXTS] + list(SHELF_EXTS.values())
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
    for d, refs in LONE_REFS.items():
        if d not in domains:
            out += [rel(d, r) for row in index_rows(d) if content_hit(row, hits)
                    for r in row["refs"] if r in refs]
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
