#!/usr/bin/env python3
"""cook resolver — Phase 1 (fingerprint-first cache + grounded signal gathering).

Mechanical only: git, file reads, hashing, JSON. No LLM. This runs BEFORE any
classification so a cache hit never wakes the model.

Subcommands
-----------
  lookup [--path P ...] [--project DIR] [--flag NAME ...] [--prose TEXT]
      Gather raw signals via the T1/T2/T4/T5 cascade (T3 plan/PRD parsing is
      left to the agent on the miss path), build a fingerprint from raw
      observable signals (NO intent label), and check the cache. Prints a JSON
      blob to stdout: status (hit|miss|stale|skip), mode (auto|explicit-flags|
      explicit-prose), fingerprint, signals, confidence, fallback, and on a hit
      the cached routing. A hit carries compile_needed: false plus payload
      {path, bytes, sections, degraded, metadata} when the entry stores a
      finished payload that still verifies (file present under .agent-skills/,
      sha256 equal, every source checksum equal, compiler unchanged, budget
      equal). Any mismatch gives status "stale" with stale_reason. A legacy
      entry without payload fields is a hit with compile_needed: true.
      --budget BYTES must equal the budget the payload was compiled with.

      --flag NAME   Pin a specific concern, domain, or global shelf (repeatable).
                    Simple flags (--security, --react, --global) are validated
                    against tag-vocabulary.json routes_to. Compound sub-ref flags
                    (--react:hooks) load a single ref from a domain shelf; format
                    is <domain>:<ref> where ref is a stem under standards/<domain>/refs/
                    (or stacks/<domain>/refs/ for a stack shelf such as python).
                    Unknown flag → non-zero exit with usage.
      --prose TEXT  Prose argument. Any non-empty prose causes status: "skip"
                    (LLM must run; no deterministic cache key possible).

  write --fingerprint F --intent I --skills S[,S...] [--tags T,...]
        [--confidence high|medium|low] [--fallback] [--degraded P,...]
        [--index IDX,...] [--flag NAME ...] [--mode MODE]
        [--payload FILE [--payload-budget BYTES]]
      Atomically upsert a cache entry (tmp + os.replace) with a tag-vocabulary
      checksum and per-index checksums. Records flags and mode on the entry.
      --payload FILE (Phase 2) also stores the finished payload: payload_path
      (absolute), payload_sha256, payload_bytes, payload_sections (headers read
      from the sibling manifest `<payload stem>.json` that cook_compile.py
      --manifest writes; [] when absent), source_checksums {skill path: sha256}
      for every skill, and compiler_checksum. Run compile first so FILE exists.
      Without --payload the entry is a legacy entry (routing only).

  classify [--prose TEXT] [--path P ...] [--project DIR]
      Mechanical canonicalization (miss path). Matches prose + gathered signals
      against tag-vocabulary.json tag names and aliases (case-insensitive,
      word-bounded; single-character aliases are ignored as noise) and folds in
      the resolver's domain/concern hints. Prints canonical_tags, routes, the
      per-tag match evidence, platform_ambiguous, and needs_llm — true when no
      domain:* route resolved or shared Apple vocabulary has no platform signal,
      i.e. the only cases where the model must read the vocab itself.

  heal --fingerprint F --degraded [P,...]
      Reconcile an existing entry's `degraded` flag with reality (Phase 3,
      feature 7 self-heal). Pass the `degraded` list the compiler just produced;
      the entry is rewritten atomically ONLY when the set actually changed —
      cleared when the file is fixed, updated when a new read fails. Mechanical,
      no LLM, so it is safe to call on the cache-hit fast path.

Paths
-----
  cook root (this file's parent.parent): vocab/tag-vocabulary.json, .agent-skills/routing.json
  project (--project, default CWD):      git surface + manifests to scan
"""
from __future__ import annotations

import argparse
import contextlib
import hashlib
import json
import os
import re
import subprocess
import sys
import tempfile
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import cook_route  # noqa: E402

COOK_ROOT = Path(__file__).resolve().parent.parent
VOCAB_FILE = COOK_ROOT / "vocab" / "tag-vocabulary.json"
STATE_DIR = COOK_ROOT / ".agent-skills"
ROUTING_FILE = STATE_DIR / "routing.json"

MANIFESTS = ["package.json", "pubspec.yaml", "tsconfig.json", "next.config.js",
              "next.config.ts", "next.config.mjs", "supabase/config.toml"]

NODE_SERVER_DEPS = {
    "express", "fastify", "@nestjs/core", "koa", "@hapi/hapi", "koa-router",
    "hono", "elysia", "@apollo/server", "apollo-server", "@trpc/server",
}

# Xcode SDK names → Apple platform shelves. Read from project.pbxproj build
# settings (SDKROOT / SUPPORTED_PLATFORMS) so a native app declares its platform.
APPLE_SDKS = {"iphoneos": "ios", "macosx": "macos"}
APPLE_PLATFORMS = ("ios", "macos")
APPLE_SHARED_TAG = "apple-shared"


def sha256_text(text: str) -> str:
    return "sha256:" + hashlib.sha256(text.encode("utf-8")).hexdigest()


def sha256_file(path: Path) -> str | None:
    try:
        return sha256_text(path.read_text())
    except OSError:
        return None


def sha256_bytes_file(path: Path) -> str | None:
    """Hash raw bytes (payloads are compared byte for byte)."""
    try:
        return "sha256:" + hashlib.sha256(path.read_bytes()).hexdigest()
    except OSError:
        return None


COMPILER_FILE = COOK_ROOT / "scripts" / "cook_compile.py"


def source_checksum(rel: str) -> str | None:
    """sha256 of one skill file. A path that leaves the cook root is never
    read (same bound the compiler applies); it records None like a missing file."""
    path = (COOK_ROOT / rel).resolve()
    if not path.is_relative_to(COOK_ROOT.resolve()):
        return None
    return sha256_file(path)


def payload_path_ok(raw: str) -> Path | None:
    """The stored payload path is only ever hashed, and only when it is an
    absolute path whose real parent directory is named `.agent-skills`."""
    try:
        p = Path(raw)
        if not p.is_absolute():
            return None
        real = p.resolve()
    except (OSError, RuntimeError):
        return None
    return real if real.parent.name == STATE_DIR.name else None


def payload_verdict(entry: dict, budget: int | None) -> tuple[str, object]:
    """Decide whether an entry's stored payload can be served.

    Returns ("legacy", None) for an entry without payload fields,
    ("ok", payload_dict) when everything still matches, else
    ("stale", reason)."""
    if "payload_path" not in entry:
        return "legacy", None
    real = payload_path_ok(entry["payload_path"])
    if real is None:
        return "stale", "payload-path-outside-agent-skills"
    if not real.is_file():
        return "stale", "payload-missing"
    if sha256_bytes_file(real) != entry.get("payload_sha256"):
        return "stale", "payload-changed"
    for rel, recorded in (entry.get("source_checksums") or {}).items():
        if source_checksum(rel) != recorded:
            return "stale", f"source-changed:{rel}"
    if entry.get("compiler_checksum") != sha256_file(COMPILER_FILE):
        return "stale", "compiler-changed"
    if entry.get("payload_budget") != budget:
        return "stale", "budget-changed"
    skills = entry.get("skills", [])
    degraded = entry.get("degraded", [])
    return "ok", {
        "path": str(real),
        "bytes": entry.get("payload_bytes"),
        "sections": entry.get("payload_sections", []),
        "degraded": degraded,
        "metadata": {
            "resolutions_applied": [],
            "dropped_for_budget": entry.get("payload_dropped", []),
        },
    }


# --------------------------------------------------------- gather (T1/T2/T4/T5)

def git_files(project: Path) -> list[str]:
    """T2 — ground truth: uncommitted + staged changes."""
    out = set()
    for cmd in (["git", "diff", "--name-only", "HEAD"],
                ["git", "status", "--porcelain"]):
        try:
            res = subprocess.run(cmd, cwd=project, capture_output=True,
                                 text=True, timeout=10)
        except (OSError, subprocess.SubprocessError):
            continue
        if res.returncode != 0:
            continue
        for line in res.stdout.splitlines():
            if not line.strip():
                continue
            # porcelain lines look like "XY path"; diff lines are bare paths.
            # X is a space for worktree-only changes (" M path"), so the prefix
            # must be sliced before any strip() — stripping first eats the
            # path's leading character.
            if cmd[1] == "status":
                if len(line) <= 3:
                    continue
                line = line[3:]
                # rename/copy entries read "orig -> dest"; keep the destination.
                if " -> " in line:
                    line = line.split(" -> ", 1)[1]
            out.add(line.strip())
    return sorted(out)


def detect_manifests(project: Path) -> list[str]:
    return [m for m in MANIFESTS if (project / m).exists()]


def manifest_frameworks(project: Path, manifests: list[str]) -> list[str]:
    fw = set()
    if any(m.startswith("next.config") for m in manifests):
        fw.add("nextjs")
    pkg = project / "package.json"
    if pkg.exists():
        try:
            data = json.loads(pkg.read_text())
            deps = {**data.get("dependencies", {}), **data.get("devDependencies", {})}
            if "next" in deps:
                fw.add("nextjs")
            if "react" in deps:
                fw.add("react")
            if "@supabase/supabase-js" in deps:
                fw.add("supabase")
            if deps.keys() & NODE_SERVER_DEPS:
                fw.add("nodejs")
        except (OSError, json.JSONDecodeError):
            pass
    if (project / "supabase" / "config.toml").exists():
        fw.add("supabase")
    if "tsconfig.json" in manifests:
        fw.add("typescript")
    pub = project / "pubspec.yaml"
    if pub.exists():
        try:
            text = pub.read_text()
            fw.add("flutter" if "flutter:" in text or "flutter\n" in text else "dart")
        except OSError:
            pass
    # Native Apple app only. Flutter and React Native/Expo projects also carry an
    # .xcodeproj under ios/ or macos/, but their shelves own those hosts; there a
    # platform shelf loads only when a changed file sits in that folder.
    if not pub.exists() and not pkg.exists():
        fw.update(xcode_platforms(project))
    return sorted(fw)


def xcode_platforms(project: Path) -> set:
    """Apple platforms declared by the project's Xcode build settings."""
    found = set()
    pbxprojs = (list(project.glob("*.xcodeproj/project.pbxproj"))
                + list(project.glob("*/*.xcodeproj/project.pbxproj")))
    for pbx in pbxprojs:
        try:
            text = pbx.read_text(errors="ignore")
        except OSError:
            continue
        for line in re.findall(r"(?:SDKROOT|SUPPORTED_PLATFORMS) = ([^;]*);", text):
            for sdk, platform in APPLE_SDKS.items():
                if re.search(r"\b" + sdk + r"\b", line):
                    found.add(platform)
    return found


def extensions(files: list[str]) -> list[str]:
    return sorted({Path(f).suffix.lower() for f in files if Path(f).suffix})


def derive_domains(files, frameworks, project: Path):
    """Extension disambiguation: (extension × path × manifest) — extension alone
    NEVER decides a domain. Returns sorted domain hints."""
    hints = set()
    has_next = "nextjs" in frameworks
    has_react = "react" in frameworks
    has_flutter = "flutter" in frameworks
    has_node = "nodejs" in frameworks
    for f in files:
        low = f.lower()
        suf = Path(low).suffix
        in_app_pages = (("/app/" in f or f.startswith("app/")
                         or "/pages/" in f or f.startswith("pages/")
                         or "src/app/" in f)
                        and not cook_route.without_next(project, f))   # v1.15.3
        server_path = (low.startswith(("server/", "src/server/"))
                       or "/server/" in low
                       or low.endswith(("server.ts", "server.js", "server.mjs",
                                        "app.ts", "app.js", "app.mjs"))
                       or ".server." in low)
        ui_file = suf in (".tsx", ".jsx", ".ts")
        if ui_file and (in_app_pages or has_next or suf != ".ts") and cook_route.not_react_file(project, f):
            # v1.14.0: Vue, or the desktop side of an Electron app: never React's.
            hints.add("typescript")
            continue
        frontend_path = (in_app_pages or low.startswith(("src/components/", "components/",
                                                         "src/app/", "app/", "pages/")))
        if suf in (".sql",) or low.endswith(".entity.ts") or "/migrations/" in low:
            hints.add("database")
        elif suf in (".graphql", ".gql"):
            hints.add("graphql")
        elif suf in (".tsx", ".jsx"):
            if has_next or in_app_pages:
                hints.add("nextjs")
            elif has_react:
                hints.add("react")
            else:
                hints.add("react")  # JSX implies React family even without dep
        elif suf == ".ts":
            if has_next or in_app_pages:
                hints.add("nextjs")
            else:
                hints.add("typescript")
                if has_node and server_path and not frontend_path:
                    hints.add("nodejs")
        elif suf == ".cjs":
            hints.add("nodejs")
        elif suf in (".js", ".mjs"):
            if has_node and server_path and not frontend_path:
                hints.add("nodejs")
        elif suf == ".dart":
            hints.add("flutter" if has_flutter else "dart")
        elif suf == ".swift":
            hints.add("swift")
        elif suf in (".py", ".pyi"):
            # v1.12.0: Python is one shelf (stacks/python, read in place), so the
            # extension alone decides it, like .swift and .dart. No manifest
            # signal: a pyproject.toml beside a web app must not pull Python
            # into a web task (route by the files touched).
            hints.add("python")
        elif suf == ".go" or Path(low).name in ("go.mod", "go.work") or Path(low).name.startswith(".golangci."):
            # Same for Go: the touched file decides, never a go.mod nearby.
            hints.add("go")
        elif suf == ".rs" or Path(low).name in RUST_FILES:
            hints.add("rust")
        elif suf in (".css", ".scss", ".sass", ".less", ".pcss", ".postcss"):
            # A stylesheet extension unambiguously means the css shelf regardless
            # of framework — like .swift→swift and .dart→dart. Utility-framework
            # (Tailwind) classes inside .tsx/.html are caught by keyword routing,
            # not here, so a JSX file still routes to its framework shelf and the
            # css shelf co-loads only when the classifier sees Tailwind signals.
            hints.add("css")

    # Supabase platform domain — a SEPARATE second pass, NOT folded into the
    # elif chain above. The chain's `.sql` arm already fires for
    # supabase/migrations/*.sql and adds `database`; folding supabase into the
    # chain would let that arm consume the file first and the elif would never
    # run, so `supabase` would silently never be added (the CG-1 failure mode).
    # Match a path SEGMENT `supabase/`, never a bare substring: a bare
    # `"supabase/" in low` also matches `mysupabase/foo.ts`, `lib/foosupabase/x.ts`
    # — false loads. The segment form catches `supabase/config.toml` (root) and
    # `src/lib/supabase/client.ts` (nested client code, correctly Supabase) while
    # rejecting the look-alikes.
    for f in files:
        low = f.lower()
        if not (low.startswith("supabase/") or "/supabase/" in low):
            continue                       # not a supabase/ segment — leave to the chain
        hints.add("supabase")
        if "/migrations/" in low and low.endswith(".sql"):
            hints.add("database")          # belt-and-braces; the .sql arm also adds it

    # Apple app platform — a SEPARATE pass, like supabase above. `.swift` alone is
    # language-only (adds `swift` in the chain); a platform shelf applies only when
    # an app marker changed: `**/*.entitlements`, `**/Info.plist`,
    # `**/PrivacyInfo.xcprivacy`. The marker's platform comes from its folder
    # (`ios/`, `macos/` — the Flutter / React Native host layout), then from the
    # platforms the Xcode project declares, then the legacy default `macos`.
    declared = [p for p in APPLE_PLATFORMS if p in frameworks]
    for f in files:
        low = f.lower()
        name = Path(low).name
        if not (name.endswith(".entitlements") or name in ("info.plist", "privacyinfo.xcprivacy")):
            continue
        parts = Path(low).parts
        if "ios" in parts:
            hints.add("ios")
        elif "macos" in parts:
            hints.add("macos")
        elif declared:
            hints.update(declared)
        else:
            hints.add("macos")

    # Kubernetes and Cloudflare (v1.13.0): a manifest is a plain .yaml file and a
    # Worker a plain .ts file, so content and the project's config decide, not names.
    if cook_route.touches_kubernetes(project, files):
        hints.add("kubernetes")
    if cook_route.touches_cloudflare(project, files):
        hints.add("cloudflare")

    if any(cook_route.is_kotlin_file(project, f) for f in files[:cook_route.SCAN_FILES]):
        hints.add("kotlin")

    if any(cook_route.is_android_file(project, f) for f in files[:cook_route.SCAN_FILES]):
        hints.add("android")

    # A shell script often has no extension, so its first line decides.
    if any(cook_route.is_shell_file(project, f) for f in files[:cook_route.SCAN_FILES]):
        hints.add("bash")

    # Vue, Electron and Tauri (v1.14.0): each touched file is judged by its own
    # package, imports and folder, not by the repository's framework.
    hints.update(cook_route.app_domains(project, files))
    if any(cook_route.vue_uses_typescript(project, f) for f in files):
        hints.add("typescript")

    # v1.16.0: a file that imports a Node.js server framework, wherever it lives.
    if any(cook_route.imports_node_server(project, f) for f in files[:cook_route.SCAN_FILES]):
        hints.add("nodejs")

    return sorted(hints)


# Path-identifiable concerns. Keyword-only concerns (security, performance)
# stay agent-matched. Patterns mirror the global/_INDEX.md cicd row and are
# deliberately precise (workflow dirs and named CI files) so pubspec.yaml,
# codegen.yml, and tailwind.config do NOT trigger a concern.
CONCERN_PATTERNS = {
    "cicd": (".github/workflows/", ".gitlab-ci.yml", "jenkinsfile",
             "fastlane/", "azure-pipelines.yml", "bitbucket-pipelines.yml"),
}


def derive_concerns(files: list[str], project: Path) -> list[str]:
    """Detect cross-cutting concerns from file paths and SDK imports. Kept apart from
    derive_domains so domains and concerns never blur (no category leak)."""
    hints = set()
    for f in files:
        low = f.lower()
        for concern, needles in CONCERN_PATTERNS.items():
            if any(n in low for n in needles):
                hints.add(concern)
    # v1.15.0: feature flags and event tracking have no file name of their own.
    hints.update(cook_route.sdk_concerns(project, files))
    hints.update(cook_route.api_concerns(project, files))       # v1.16.0
    return sorted(hints)


def gather(explicit_paths: list[str], project: Path) -> dict:
    source = "none"
    files: list[str] = []
    if explicit_paths:                       # T1
        files = sorted(set(explicit_paths))
        source = "explicit"
    if not files:                            # T2
        gf = git_files(project)
        if gf:
            files, source = gf, "git"
    manifests = detect_manifests(project)    # T4
    frameworks = manifest_frameworks(project, manifests)
    if not files and frameworks:             # greenfield: manifest only
        source = "manifest"
    domain_hints = derive_domains(files, frameworks, project)
    concern_hints = derive_concerns(files, project)

    # mechanical confidence floor (LLM may refine on the miss path). A recognised
    # CI file is as strong a signal as a recognised source extension.
    if domain_hints or concern_hints:
        confidence, fallback = "high", False
    elif files or frameworks:
        confidence, fallback = "medium", False
    else:                                    # T5 — nothing observable
        confidence, fallback = "low", True

    skip = cook_route.skip_tags(project, files)
    return {
        "source": source,
        "files": files,
        "content_hits": cook_route.scan_contents(project, files),
        "extensions": extensions(files),
        "frameworks": frameworks,
        "domain_hints": domain_hints,
        "concern_hints": concern_hints,
        # Only copies of shelves a touched file points at: a web task in a
        # project with a python setup copy keeps its old cache key.
        "project_copies": [d for d in cook_route.project_copies(project) if d in domain_hints],
        "confidence": confidence,
        "fallback": fallback,
        # v1.14.0: tags the touched files rule out. Absent when none are.
        **({"skip_tags": skip} if skip else {}),
    }


def valid_flags() -> set:
    """Compute the valid simple --flag set at runtime from vocab routes_to.

    Strips any prefix (concern:/domain:/shelf:) from every routes_to target.
    Never hard-codes flag names — vocab is the only source.
    """
    vocab = json.loads(VOCAB_FILE.read_text())
    flags = set()
    for tag_data in vocab["tags"].values():
        for target in tag_data.get("routes_to", []):
            parts = target.split(":", 1)
            if len(parts) == 2:
                flags.add(parts[1])
    return flags


def valid_domain_flags() -> set:
    """Return only domain-type flag names (support sub-ref syntax <domain>:<ref>)."""
    vocab = json.loads(VOCAB_FILE.read_text())
    domains = set()
    for tag_data in vocab["tags"].values():
        for target in tag_data.get("routes_to", []):
            if target.startswith("domain:"):
                domains.add(target.split(":", 1)[1])
    return domains


def valid_sub_flags(domain: str) -> set:
    """Return valid ref stems for a domain (file names without .md extension)."""
    return set(cook_route.refs_of(domain))  # standards/<d>/refs, or a stack shelf's refs


def fingerprint(signals: dict, flags=None) -> str:
    """Hash of RAW OBSERVABLE SIGNALS ONLY — deliberately excludes intent label,
    so the cache can be checked before classification.

    When flags is non-empty, they are folded into the basis so flag-overrides
    produce distinct cache entries from auto-mode entries on the same surface.
    Empty/absent flags must NOT change the basis — existing auto-mode entries
    must remain valid after the upgrade (B2 backwards-compat guarantee).
    """
    basis = {
        "files": signals["files"],
        "frameworks": signals["frameworks"],
        "domain_hints": signals["domain_hints"],
        "concern_hints": signals["concern_hints"],
    }
    if signals.get("content_hits"):
        # v1.2.0 P5b: a file's content can select a ref (an inline test), so the
        # key must change with it. Absent when nothing matched: old keys stay valid.
        basis["content_hits"] = signals["content_hits"]
    if signals.get("project_copies"):
        # v1.12.0: the project holds its own copy of a stack shelf, so the payload
        # leaves that shelf out; the key must change with it. Absent otherwise.
        basis["project_copies"] = signals["project_copies"]
    if signals.get("skip_tags"):
        # v1.14.0: the packages of the touched files rule these tags out.
        basis["skip_tags"] = signals["skip_tags"]
    if flags:
        basis["flags"] = sorted(flags)
        # v1.2.0 P5: a bare domain flag now selects refs from `files`; entries
        # built under the old full-shelf rule must not be served. Explicit-flags
        # keys only; auto-mode keys stay byte-identical.
        # v1.6.0: 3 — `--ios` / `--macos` co-load the shared `apple` shelf.
        basis["flag_rules"] = 3
    return hashlib.sha256(json.dumps(basis, sort_keys=True).encode("utf-8")).hexdigest()[:16]


# ----------------------------------------------------------------- cache I/O

def load_routing() -> tuple[dict, bool]:
    """Return (routing, corrupt).

    corrupt is True only when the file exists but cannot be parsed — a missing
    file is a clean cold cache, not corruption. Component 8 (hard-failure
    fallback) keys off this: a corrupt cache must degrade to greedy routing, not
    masquerade as an ordinary miss that silently rebuilds and drops nothing.
    """
    if ROUTING_FILE.exists():
        try:
            return json.loads(ROUTING_FILE.read_text()), False
        except (OSError, json.JSONDecodeError):
            return {"version": 1, "entries": {}}, True
    return {"version": 1, "entries": {}}, False


def atomic_write(data: dict):
    """Write the routing file through a temp file unique to this writer, then
    rename it into place, so two writers never share (and clobber) one temp."""
    STATE_DIR.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(prefix=ROUTING_FILE.name + ".", suffix=".tmp", dir=STATE_DIR)
    try:
        with os.fdopen(fd, "w") as fh:
            fh.write(json.dumps(data, indent=2))
        os.replace(tmp, ROUTING_FILE)        # atomic rename
    except BaseException:
        with contextlib.suppress(OSError):
            os.unlink(tmp)
        raise


@contextlib.contextmanager
def routing_lock():
    """Hold an exclusive lock on the routing file for one read-modify-write, so
    concurrent `write` / `heal` runs can't drop each other's entries. Where
    file locks are unavailable (no fcntl), runs unlocked as before."""
    try:
        import fcntl
    except ImportError:                       # pragma: no cover - non-POSIX
        yield
        return
    STATE_DIR.mkdir(parents=True, exist_ok=True)
    with open(STATE_DIR / (ROUTING_FILE.name + ".lock"), "a") as fh:
        fcntl.flock(fh, fcntl.LOCK_EX)
        try:
            yield
        finally:
            fcntl.flock(fh, fcntl.LOCK_UN)


def entry_is_fresh(entry: dict) -> bool:
    """Feature 4: vocab checksum + index checksums must still match."""
    if entry.get("vocab_checksum") != sha256_file(VOCAB_FILE):
        return False
    for idx, recorded in entry.get("index_checksums", {}).items():
        if sha256_file(COOK_ROOT / idx) != recorded:
            return False
    return True


# ----------------------------------------------------------------- commands

class CookError(Exception):
    """A user-facing failure. `lines` are printed to stderr as-is by the CLI
    wrapper, which then exits with `code`."""

    def __init__(self, lines, code=1):
        super().__init__("; ".join(lines))
        self.lines = list(lines)
        self.code = code


def check_flags(flags):
    """Validate flags: simple ones against vocab, compound domain:ref ones
    against disk. Raises CookError (CLI text preserved) on any failure."""
    all_valid = valid_flags()
    all_domains = valid_domain_flags()
    errors = []
    for f in flags:
        if ":" in f:
            domain_part, ref_part = f.split(":", 1)
            if domain_part not in all_domains:
                errors.append(
                    f"'{f}': sub-ref syntax requires a domain left of ':', "
                    f"'{domain_part}' is not a domain flag"
                )
            else:
                valid_refs = valid_sub_flags(domain_part) | {"all"}
                if ref_part not in valid_refs:
                    errors.append(
                        f"'{f}': '{ref_part}' not found in {domain_part}/refs/ "
                        f"(valid: {', '.join(sorted(valid_refs))})"
                    )
        elif f not in all_valid:
            errors.append(f"unknown flag '{f}'")
    if errors:
        raise CookError([f"Error: {e}" for e in errors]
                        + [f"Valid simple flags: {', '.join(sorted(all_valid))}"])


def do_lookup(path, project, flags, prose, budget, signals=None) -> dict:
    """Callable core of `lookup`. Returns the result dict the CLI prints.
    `signals` may be passed in to avoid gathering twice in one process."""
    project = Path(project).resolve() if project else Path.cwd()
    if signals is None:
        signals = gather(path or [], project)
    flags = flags or []
    prose = (prose or "").strip()

    if flags:
        check_flags(flags)

    # Explicit-prose path: skip cache entirely.
    # LLM must interpret prose; no deterministic key is possible without either
    # requiring verbatim string equality (useless) or normalising with an LLM
    # (defeats the cache's guarantee that a hit never wakes the model).
    if prose:
        return {
            "status": "skip",
            "mode": "explicit-prose",
            "flags": sorted(flags),
            "prose": prose,
            "signals": signals,
            "confidence": signals["confidence"],
            "fallback": False,   # explicit args override the broad-load safety net
            "routing": None,
        }

    # Auto or explicit-flags path
    fp = fingerprint(signals, flags or None)
    routing, corrupt = load_routing()

    if corrupt:
        # Component 8 — hard-failure fallback. The cache is unusable, but the
        # signals were gathered mechanically and are still trustworthy. Degrade
        # to greedy routing: the agent loads the P0 floor + every domain the
        # signals point at, broadly. Only the efficiency gain is lost.
        return {
            "status": "fallback",
            "fingerprint": fp,
            "signals": signals,
            "confidence": signals["confidence"],
            "fallback": True,
            "cache_corrupt": True,
            "routing": None,
        }

    entry = routing["entries"].get(fp)

    stale_reason = None
    compile_needed = True
    payload_env = None
    if entry is None:
        status, payload = "miss", None
    elif not entry_is_fresh(entry):
        status, payload = "stale", None
        stale_reason = "vocab-or-index-changed"
    else:
        verdict, detail = payload_verdict(entry, budget)
        if verdict == "stale":
            status, payload, stale_reason = "stale", None, detail
        else:
            status, payload = "hit", entry
            if verdict == "ok":
                compile_needed, payload_env = False, detail

    # Explicit-flags mode forces fallback: false — the user's flags are the load
    # surface regardless of what gather() could observe on the signal surface.
    mode = "explicit-flags" if flags else "auto"
    effective_fallback = False if flags else signals["fallback"]

    result = {
        "status": status,
        "mode": mode,
        "fingerprint": fp,
        "signals": signals,
        "confidence": signals["confidence"],
        "fallback": effective_fallback,
        "routing": payload,
        "compile_needed": compile_needed,
    }
    if stale_reason:
        result["stale_reason"] = stale_reason
    if payload_env is not None:
        result["payload"] = payload_env
    if flags:
        result["flags"] = sorted(flags)
    return result


def cmd_lookup(args):
    try:
        result = do_lookup(args.path, args.project, args.flag, args.prose,
                           args.budget)
    except CookError as exc:
        for line in exc.lines:
            print(line, file=sys.stderr)
        sys.exit(exc.code)
    print(json.dumps(result, indent=2))


# Names of Rust's own config files (compared in lower case).
RUST_FILES = {"cargo.toml", "rust-toolchain", "rust-toolchain.toml", "clippy.toml", ".clippy.toml",
              "rustfmt.toml", ".rustfmt.toml", "deny.toml"}
# Rust the colour or the metal, not the language.
NOT_RUST_RE = re.compile(
    r"\brust[- ](?:colou?r\w*|red|orange|brown|belt|proof|stains?|tones?|shades?|hue|accent|background|theme)\b"
    r"|\b(?:colou?r|shade|tone|hue|background|accent)s?(?: (?:of|to|is|in|as))? (?:a |the )?rust\b")


def do_classify(prose, signals, extra_tags=None) -> dict:
    """Mechanical alias matching: prose + signals -> canonical tags -> routes.

    Replaces the LLM's vocab read on the common miss path. The model is only
    needed when this returns needs_llm: true (no domain resolved), which keeps
    classification deterministic and vocab-file reads out of the context.

    `extra_tags` (resume path of cook_run.py) are canonical tags the model
    supplied; known ones are folded in like any matched tag, unknown ones are
    reported under `ignored_tags` (the key appears only when extra_tags is given).
    """
    prose = (prose or "").strip()

    # Aliases match prose, extensions, frameworks and whole path segments. A path
    # segment is one `/`-separated part of a touched path, compared in full
    # (`package.json`, `layout.tsx`, `Dockerfile`). An alias never matches inside a
    # file name, so `index.html` is not `index` and `layout.scss` is not `Layout`.
    # Aliases that start with `.` also match the end of a file name (`.d.ts`).
    files = signals["files"]
    hay = " ".join([prose] + signals["extensions"] + signals["frameworks"]).lower()
    segments = {seg.lower() for f in files for seg in f.split("/") if seg}
    names = [f.rsplit("/", 1)[-1].lower() for f in files]

    tags = json.loads(VOCAB_FILE.read_text())["tags"]
    matched: dict[str, dict] = {}
    for tag, data in tags.items():
        needles = ([tag] if data.get("match_name", True) else []) + data.get("aliases", [])
        for needle in needles:
            n = needle.lower()
            if len(n) < 2:
                continue  # single-char aliases ('!') match everything — noise
            if (re.search(r"(?<![a-z0-9])" + re.escape(n) + r"(?![a-z0-9])", hay)
                    or n in segments
                    or (n.startswith(".") and any(x.endswith(n) for x in names))):
                matched[tag] = {"routes_to": data["routes_to"], "matched_on": needle}
                break

    # Fold in mechanically derived hints even without a textual alias hit.
    for hint_key, kind in (("domain_hints", "domain_hint"),
                           ("concern_hints", "concern_hint")):
        for h in signals[hint_key]:
            if h not in tags:       # a shelf whose tag has another name (go: golang, bash: shell-script)
                h = next((t for t, d in tags.items() if d["routes_to"] == [f"domain:{h}"]), h)
            if h in tags and h not in matched:
                matched[h] = {"routes_to": tags[h]["routes_to"],
                              "matched_on": f"signal:{kind}:{h}"}

    for t in cook_route.api_prose(prose, signals["frameworks"]):       # v1.16.0
        matched.setdefault(t, {"routes_to": tags[t]["routes_to"], "matched_on": "wording"})

    ignored = []
    for t in extra_tags or []:
        if t in tags:
            matched.setdefault(t, {"routes_to": tags[t]["routes_to"],
                                   "matched_on": "llm"})
        else:
            ignored.append(t)

    # Tags the touched files rule out (a Vue component is not React's, although it
    # has props). A task that names the framework keeps it; Vue 2 never gets Vue 3 rules.
    for t in signals.get("skip_tags", ()):
        named = {"react": r"react|jsx", "nextjs": r"next\.?js", "typescript": r"typescript",
                 "nodejs": r"node\.?js", "electron": r"electron", "tauri": r"tauri"}.get(t)
        if not (named and re.search(r"(?<![a-z0-9])(?:" + named + r")(?![a-z0-9])", prose.lower())):
            matched.pop(t, None)

    if (matched.get("rust", {}).get("matched_on") == "rust" and "rust" not in signals["domain_hints"]
            and "rust" not in (extra_tags or [])
            and not re.search(r"(?<![a-z0-9])rust(?![a-z0-9])", NOT_RUST_RE.sub(" ", hay))):
        matched.pop("rust")

    # "Fix the layout on Android" in a web, Flutter or React Native project is not a
    # native Android task. With no file to judge by, a native one needs Kotlin too.
    if "android" in matched and "android" not in signals["domain_hints"] and "android" not in (extra_tags or []):
        if matched["android"]["matched_on"] == "android" and (files or signals["frameworks"]):
            matched.pop("android")
        elif not files:
            matched.setdefault("kotlin", {"routes_to": tags["kotlin"]["routes_to"], "matched_on": "android"})

    # "A shell script for macOS" is not a Mac app task, unless it signs or ships one.
    if (matched.get("macos", {}).get("matched_on") == "macos" and "shell-script" in matched
            and "macos" not in signals["domain_hints"] and "macos" not in (extra_tags or [])
            and all(Path(f).suffix.lower() in cook_route.SHELL_EXTS for f in files)
            and not re.search(r"notari[sz]|codesign|\bsign|gatekeeper|xcode|app store|\bdmg\b|appkit|swift", prose.lower())):
        matched.pop("macos")

    # Shared Apple vocabulary (SwiftUI, SwiftData, Keychain, ...) is valid on both
    # iOS and macOS. Narrow it to the platform the task already shows — a matched
    # platform tag, a declared Xcode platform, or a marker-file hint. With none,
    # route nowhere and say so: wrong-platform rules are worse than none.
    platform_ambiguous = False
    if APPLE_SHARED_TAG in matched:
        known = [p for p in APPLE_PLATFORMS
                 if p in matched or p in signals["frameworks"] or p in signals["domain_hints"]]
        matched[APPLE_SHARED_TAG]["routes_to"] = [f"domain:{p}" for p in known]
        platform_ambiguous = not known

    routes = sorted({r for m in matched.values() for r in m["routes_to"]})
    result = {
        "canonical_tags": sorted(matched),
        "routes": routes,
        "matched": matched,
        "signals": signals,
        "platform_ambiguous": platform_ambiguous,
        "needs_llm": platform_ambiguous or not any(r.startswith("domain:") for r in routes),
    }
    if extra_tags is not None:
        result["ignored_tags"] = ignored
    return result


def cmd_classify(args):
    project = Path(args.project).resolve() if args.project else Path.cwd()
    signals = gather(args.path or [], project)
    result = do_classify(args.prose, signals)
    print(json.dumps(result, separators=(",", ":")))


def do_write(*, fingerprint, skills, intent="unspecified", tags="",
             confidence="high", fallback=False, degraded="", index="",
             flags=None, mode=None, payload=None, payload_budget=None) -> dict:
    """Callable core of `write`. `skills`, `tags`, `degraded`, `index` are the
    comma-separated strings the CLI takes. Raises CookError on a bad --payload."""
    skills = [s for s in skills.split(",") if s]
    indexes = [i for i in (index or "").split(",") if i]
    flags = flags or []
    mode = mode if mode else ("explicit-flags" if flags else "auto")
    entry = {
        "intent": intent,
        "skills": skills,
        "canonical_tags": [t for t in (tags or "").split(",") if t],
        "confidence": confidence,
        "fallback": fallback,
        "degraded": [d for d in (degraded or "").split(",") if d],
        "vocab_checksum": sha256_file(VOCAB_FILE),
        "index_checksums": {i: sha256_file(COOK_ROOT / i) for i in indexes},
        "decided_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "mode": mode,
    }
    if flags:
        entry["flags"] = sorted(flags)
    if payload:
        pay = Path(payload).resolve()
        digest = sha256_bytes_file(pay)
        if digest is None:
            raise CookError([f"Error: --payload file unreadable: {payload}"])
        if pay.parent.name != STATE_DIR.name:
            raise CookError(["Error: --payload must live in an .agent-skills/ directory"])
        headers, rels = [], []
        mf = pay.with_suffix(".json")
        try:
            rows = json.loads(mf.read_text())
            headers = [r["header"] for r in rows]
            rels = [r["rel"] for r in rows]
        except (OSError, ValueError, KeyError, TypeError):
            pass
        dropped = []
        if rels:
            dropped = [s for s in dict.fromkeys(skills)
                       if s not in rels and s not in entry["degraded"]]
        entry.update({
            "payload_path": str(pay),
            "payload_sha256": digest,
            "payload_bytes": pay.stat().st_size,
            "payload_sections": headers,
            "payload_dropped": dropped,
            "payload_budget": payload_budget,
            "source_checksums": {s: source_checksum(s) for s in skills},
            "compiler_checksum": sha256_file(COMPILER_FILE),
        })
    with routing_lock():                  # re-read under the lock: keep other writers' entries
        routing, _ = load_routing()       # a corrupt cache is overwritten fresh
        routing["entries"][fingerprint] = entry
        atomic_write(routing)
    return {"status": "written", "fingerprint": fingerprint}


def cmd_write(args):
    try:
        result = do_write(fingerprint=args.fingerprint, skills=args.skills,
                          intent=args.intent, tags=args.tags,
                          confidence=args.confidence, fallback=args.fallback,
                          degraded=args.degraded, index=args.index,
                          flags=args.flag, mode=args.mode, payload=args.payload,
                          payload_budget=args.payload_budget)
    except CookError as exc:
        for line in exc.lines:
            print(line, file=sys.stderr)
        sys.exit(exc.code)
    print(json.dumps(result))


def cmd_heal(args):
    """Feature 7 self-heal. Reconcile the stored `degraded` flag with the list
    the compiler just produced, rewriting the entry only when the set changed.

    The routing decision itself (skills, tags, intent, confidence) is never
    touched — a content-read failure must not corrupt a correct routing. The
    compiler re-reads every path each run, so the fresh `degraded` list is
    ground truth: empty once the file is fixed (entry heals), or naming the new
    failure. Because the comparison happens here in code, the cache-hit caller
    stays model-free."""
    with routing_lock():
        _heal(args)


def _heal(args):
    routing, corrupt = load_routing()
    if corrupt:
        print(json.dumps({"status": "noop", "reason": "cache-corrupt",
                          "fingerprint": args.fingerprint}))
        return
    entry = routing["entries"].get(args.fingerprint)
    if entry is None:
        print(json.dumps({"status": "noop", "reason": "no-entry",
                          "fingerprint": args.fingerprint}))
        return

    new_degraded = sorted({d for d in (args.degraded or "").split(",") if d})
    old_degraded = sorted(entry.get("degraded", []))
    if new_degraded == old_degraded:
        print(json.dumps({"status": "unchanged", "fingerprint": args.fingerprint,
                          "degraded": new_degraded}))
        return

    entry["degraded"] = new_degraded
    entry["healed_at"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    routing["entries"][args.fingerprint] = entry
    atomic_write(routing)
    status = "healed" if not new_degraded else "degraded-updated"
    print(json.dumps({"status": status, "fingerprint": args.fingerprint,
                      "degraded": new_degraded, "previous": old_degraded}))


def main():
    p = argparse.ArgumentParser(description="cook resolver (Phase 1)")
    sub = p.add_subparsers(dest="cmd", required=True)

    lk = sub.add_parser("lookup")
    lk.add_argument("--path", action="append", help="explicit file path (repeatable)")
    lk.add_argument("--project", help="project dir to scan (default CWD)")
    lk.add_argument("--flag", action="append", metavar="NAME",
                    help="pin a concern or domain flag (repeatable); validated against vocab")
    lk.add_argument("--prose", metavar="TEXT",
                    help="prose argument; any non-empty value skips the cache (status: skip)")
    lk.add_argument("--budget", type=int, default=None, metavar="BYTES",
                    help="payload cap the caller will compile with; a stored payload "
                         "built with a different cap is stale")
    lk.set_defaults(func=cmd_lookup)

    cl = sub.add_parser("classify")
    cl.add_argument("--prose", metavar="TEXT", help="prose to match against the vocab")
    cl.add_argument("--path", action="append", help="explicit file path (repeatable)")
    cl.add_argument("--project", help="project dir to scan (default CWD)")
    cl.set_defaults(func=cmd_classify)

    wr = sub.add_parser("write")
    wr.add_argument("--fingerprint", required=True)
    wr.add_argument("--intent", default="unspecified",
                    help="diagnostic label recorded on the entry; never routes")
    wr.add_argument("--skills", required=True, help="comma-separated skill paths")
    wr.add_argument("--tags", help="comma-separated canonical tags")
    wr.add_argument("--confidence", default="high", choices=["high", "medium", "low"])
    wr.add_argument("--fallback", action="store_true")
    wr.add_argument("--degraded", help="comma-separated failed paths")
    wr.add_argument("--index", help="comma-separated _INDEX.md paths to checksum")
    wr.add_argument("--flag", action="append", metavar="NAME",
                    help="flags used for this lookup (repeatable; recorded on entry)")
    wr.add_argument("--mode", choices=["auto", "explicit-flags"],
                    help="mode recorded on entry (default: explicit-flags if --flag, else auto)")
    wr.add_argument("--payload", metavar="FILE",
                    help="finished payload file (compile first); stores its hash and "
                         "source checksums so a hit can skip the compile")
    wr.add_argument("--payload-budget", type=int, default=None, metavar="BYTES",
                    help="--budget the payload was compiled with (omit if none)")
    # accepted for CLI symmetry with lookup/classify, then ignored: the routing
    # cache is per-install and keyed by fingerprint alone, never per-project.
    wr.add_argument("--project", help=argparse.SUPPRESS)
    wr.set_defaults(func=cmd_write)

    hl = sub.add_parser("heal")
    hl.add_argument("--fingerprint", required=True)
    hl.add_argument("--degraded", default="",
                    help="comma-separated paths that failed THIS run (empty = all read OK)")
    hl.add_argument("--project", help=argparse.SUPPRESS)
    hl.set_defaults(func=cmd_heal)

    args = p.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
