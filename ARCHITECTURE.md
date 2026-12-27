# Architecture

## Overview

Cook is a keyword-driven standards orchestrator with a cache-first control flow. Cook resolves observable signals, checks a fingerprint cache before any classification, and compiles a single standards payload from the matching rule libraries under `standards/`. The compiled output is deterministic and model-free on cache hits.

```
SKILL.md (cook)               thin entry point: the one command + the needs_llm branch
├── refs/
│   ├── protocol-cook.md      run command, management flags (telemetry, --setup, --update), needs_llm rule (read when /cook has args)
│   ├── protocol-explicit.md  flag/prose grammar (for parsing by hand; the script does it)
│   ├── protocol-manual.md    step-by-step flow + explicit path-list rules (humans, debugging)
│   ├── protocol-setup.md     setup protocol: prefs from CLAUDE.md, the table, ASK rows, custom menu (read only on setup)
│   └── telemetry.md          opt-in fire log contract
├── vocab/
│   ├── intent-vocabulary.json   intent label constraints
│   └── tag-vocabulary.json      canonical tag set + routes_to mappings
├── scripts/
│   ├── cook_run.py              single-call entry point: the whole pipeline in one process
│   ├── cook_route.py            skill-list rules (auto routes, explicit flags) + --explain reasons
│   ├── cook_cache.py            resolver: fingerprint, lookup, classify, write, heal
│   ├── cook_compile.py          compiler: dedup, bucket, concatenate
│   ├── check_index_routes.py    CI validator: _INDEX.md route integrity
│   ├── cook_stack.py            project setup: setup / status / update / remove a stack
│   ├── cook_update.py           updates the installed cook itself (/cook --update)
│   ├── cook_layer.py            layering onto a project's existing configs (used by cook_stack)
│   ├── cook_detect.py           finds a repo's parts and builds custom stacks from their own tools
│   ├── cook_hook.py             Claude Code hook runner (pre-edit, post-edit, stop)
│   ├── cook_shell.py            shell script checks, an add-on beside any stack
│   └── check_stacks.py          validator: stack.json files against stacks/stack.schema.json
├── stacks/
│   ├── SPEC.md                  stack.json fields, command meanings, exit codes
│   ├── stack.schema.json        JSON Schema for stack.json (and v1.8.0 parts[])
│   ├── web/                     TypeScript + React + Vite + Vitest + Playwright + ESLint
│   ├── go/                      go vet + golangci-lint v2 + go test + govulncheck + ast-grep (installs nothing); rules also routed in place, like python/
│   ├── rust/                    Clippy + rustfmt + cargo test + cargo-deny + ast-grep (installs nothing); its rules stay in standards/rust/
│   ├── kotlin/                  Kotlin compiler + Android Lint + ktlint + Gradle test + ast-grep (installs nothing); its rules stay in standards/kotlin/ and standards/android/
│   └── python/                  uv + Ruff + ty + pytest + ast-grep
│       ├── stack.json           manifest: files, packages, commands, protectedFiles, layer, floor
│       ├── SKILL.md, refs/      rules a tool cannot check (copied into the project; since v1.12.0 also routed in place)
│       ├── _INDEX.md            routing index the router reads in place (v1.12.0; not copied)
│       ├── <config files>       copied into an empty project (files[])
│       ├── layer/               cook base configs for projects with their own (copied to .cook/<stack>/)
│       ├── floor/               ast-grep security floor: sgconfig.yml + rules/ (copied to .cook/<stack>/floor/);
│       │                        candidates/ (go, rust, kotlin): rules + when/ triggers, added only when the code uses the area
│       └── fixtures/, test.mjs, floor/rule-tests/, MIGRATION.md   proof and history (repo only, not installed)
└── standards/
    ├── global/          universal P0 rules + concern refs (security, auth, crypto, AI features, ...)
    ├── flutter/         Flutter/Dart UI
    ├── dart/            Dart 3 language
    ├── swift/           Swift 6 language
    ├── apple/           shared iOS + macOS rules (signing, privacy, Keychain, SwiftUI state) — co-loads with ios and macos
    ├── ios/             iOS/iPadOS app platform (SwiftUI/UIKit) — pairs with swift and apple
    ├── macos/           macOS app platform (SwiftUI/AppKit) — pairs with swift and apple
    ├── nextjs/          Next.js App Router
    ├── react/           React (non-Next)
    ├── css/             CSS presentation layer (cascade, layout, theming) + Tailwind ref
    ├── typescript/      TypeScript 7 language
    ├── nodejs/          Node.js runtime (event loop, streams, process lifecycle)
    ├── database/        Any SQL engine + Redis; one ref each for PostgreSQL, MySQL, SQLite
    ├── bash/            Bash and sh scripts; ref for Mac, Linux and sh differences
    ├── rust/            Rust language; refs for async, unsafe and library APIs — co-loads with tauri
    ├── kotlin/          Kotlin language; refs for coroutines, tests, Spring and Ktor
    ├── android/         Native Android platform (Compose, security, builds, Play) — pairs with kotlin
    ├── vue/             Vue 3 components, Pinia, Vue Router
    ├── electron/        Electron main process, preload, packaging
    ├── tauri/           Tauri 2 commands, capabilities, updates
    ├── supabase/        Supabase platform (RLS, keys, Edge functions) — co-loads with database
    ├── graphql/         GraphQL schema + resolvers
    ├── cloudflare/      Cloudflare Workers, KV, D1, R2, Queues, Durable Objects
    └── kubernetes/      Kubernetes manifests, Kustomize, Helm charts
```

Each `standards/` folder contains a `SKILL.md`, an `_INDEX.md` (concern/ref routing table), and a `refs/` directory of detailed ref files.

The installed tree lives at `~/.claude/skills/cook` and that is the single source
of truth. There is one copy on disk, so nothing can drift.

---

## Protocol

The model runs one command, `scripts/cook_run.py`, and reads one JSON envelope. The script does the resolve, classify, route, compile, cache-write and telemetry work in a single process, importing `cook_cache`, `cook_compile`, `cook_route` and `cook_telemetry` as modules. Every old subcommand still works on its own for humans and debugging; the step-by-step text is in `refs/protocol-manual.md`.

The only model-side branching is Step 0 (the management flags `--init`, `--enable-telemetry`, `--disable-telemetry`, `--status`, `--setup` and `--update`, intercepted before routing; see [Telemetry](#telemetry)) and the `needs_llm` branch below.

| Path | Condition | LLM? | Cache write? |
|---|---|---|---|
| **Cache hit** | fingerprint present and fresh | No | No |
| **Miss** | no cache entry or stale | Only if nothing resolves (`needs_llm`) | Yes |
| **Fallback** | cache file corrupt | No | No |

### What `cook_run.py` does

1. **Resolve.** Builds a fingerprint from raw observable signals (files, frameworks, domain hints, concern hints) and checks the cache. Extensions are emitted as signals for classification but are not part of the fingerprint.
2. **Hit.** The routing is cached and fresh, and the entry stores a finished payload: the script returns that payload with no compile and no `heal`. A changed source standard, a missing payload file or a changed compiler makes the entry `stale`. The auto-mode key holds the touched files, not the task text, so on a hit the script also matches the task text against the vocab (mechanical, no model): when the task names a shelf or ref the cached entry lacks (for example "React" on a lone `.ts` file), the entry is `stale` and is rebuilt for this task.
3. **Miss or stale.** Matches the signals against the aliases in `vocab/tag-vocabulary.json`. The resulting canonical tags route to `concern:*` and `domain:*` targets.
4. **Skill list.** `cook_route.py` derives it: global `SKILL.md` (P0, auto mode only), each routed concern ref, each routed domain `SKILL.md` plus the refs its `_INDEX.md` selects by file pattern, content signal (`content:<token>` in a touched source file, scanned once by `scan_contents`) or keyword, plus the shelf's core refs: an `_INDEX.md` line `Core refs (auto mode): ...` loads whenever that domain routes in auto mode (today only typescript uses it, for `global/error-handling`; react's core refs moved into its `SKILL.md` in v1.6.0). The `ios` and `macos` vocab tags also route to `domain:apple`, so every iOS or macOS task gets the shared Apple shelf. Stack shelves (v1.12.0): a domain on `STACK_SHELVES` in `cook_route.py` (today only `python`) that has no `standards/<d>/` folder is read in place from `stacks/<d>/` (`SKILL.md`, `refs/`, `_INDEX.md`), so the stack's rules serve every task of that language without a copy; a `.py` or `.pyi` file is the domain hint, and no manifest is, so a `pyproject.toml` beside a web app never adds Python to a web task. A stack shelf's `content:` signals are matched only in its own language's files (`STACK_EXTS`). When the project holds the setup copy (`.claude/skills/cook-<d>/`), `cook_run.py` leaves every `stacks/<d>/` file out on every path, the envelope says `project_copies`, and the cache key includes it. Payload headers and the budget drop order treat a stack shelf like any domain shelf. Database engine (v1.14.0): `database/SKILL.md` holds the rules true for every SQL engine and each engine has its own ref. `db_engines` finds the engines from the first source that says anything: the task text, touched files, the nearest folder that declares one (ORM config, then the connection URL in an example env file, a Compose image, or a driver package; a real `.env` is never read), the project's other folders when they agree, then words only one engine uses. `fit_engine_files` adds those engines' refs and leaves the others out (`engine_skipped`). With no evidence only the any-engine rules load and the envelope says `engine_unknown`. A task about Redis alone gets no engine file, and an explicit `--database` only ever adds. A Cloudflare project whose config binds D1 counts as SQLite (v1.13.0). Kubernetes and Cloudflare (v1.13.0): a manifest is a plain YAML file and a Worker a plain script, so `touches_kubernetes` reads touched `.yaml`/`.yml` files (`apiVersion:` and `kind:` at line start in one document, minus other tools' configs; counted apart from the content scan) and `touches_cloudflare` looks for a Wrangler or `cf` config in the nearest package folder; both add a domain hint. Cypress (v1.13.0): Cypress files are left out of the content scan, and on a Cypress-only task (`cypress_only`) the typescript and react `testing` refs, written for other runners, stay out. Vue, Electron and Tauri (v1.14.0): `app_domains` judges each touched file by its own package, imports and folder, not by the repository's framework; `skip_tags` then removes tags those files rule out (React and Next.js in a Vue package or on an Electron main file, TypeScript on a Tauri Rust file, Vue 3 rules in a Vue 2 project) unless the task names that framework, and joins the cache key when it is not empty. Aliases match prose, extensions, frameworks and whole path segments, never part of a file name. Explicit flags use the path-list rules in `cook_route.py` instead.
5. **Compile.** `cook_compile.py` deduplicates, buckets by layer (Universal → Domain → Concern), strips YAML frontmatter, concatenates with terse section headers, and writes the markdown and a section manifest. The payload content never transits the model's context.
6. **Persist.** Writes the routing entry with the payload path (miss path only; never on a corrupt cache or for prose). Read failures are not routing failures and do not suppress the write; the compiler's `degraded` list is stamped onto the entry.
7. **Record.** Best-effort telemetry; a failure never changes the exit code or the envelope.

On a corrupt cache (`cache_corrupt: true`) the script routes greedily: P0, every domain in `signals.domain_hints`, and all concern refs. It skips the cache write.

### The `needs_llm` branch

When no `domain:*` route resolves, or shared Apple vocabulary is ambiguous between iOS and macOS, the script stops after classify and returns `needs_llm: true` with `llm_input` (vocab path, raw signals, matched tags). The model picks canonical tags (never invents one) and runs `cook_run.py --resume <fingerprint> --tags <list>`. This is the only two-call path.

### The envelope

`mode`, `status` (`hit|miss|stale|skip|needs_llm`), `fingerprint`, `payload` (`path`, `bytes`), `manifest_path`, `sections` (`header`, `rel`, `bytes` per payload section; the one list of section names), `degraded`, `dropped_for_budget`, `needs_llm`, `platform_ambiguous`. Optional: `stale_reason`, `llm_input`, `cache_corrupt`, `ignored_tags`, `skills` (`--show-skills`) and `explain` (`--explain`).

Subagents do not get copies of the payload. A caller passes the payload path, and a subagent runs `python3 scripts/cook_compile.py slice --payload <path> --section <header|rel>` to read only the sections it needs (contract: `refs/payload-reuse.md`). `cook_run.py --consumer <label>` tags the telemetry record so `--status` shows reuse against reinjection.

`--explain` adds one object: `loaded` (per file, why it loaded: route tag and matched alias, `_INDEX.md` file pattern or keyword, flag, P0, or "kept from the cached routing entry") and `dropped` (per sibling file in the loaded shelves, why not). It changes no other envelope field and not the payload.

The model returns the envelope (`payload`, `degraded`, `dropped_for_budget`) to the invoking agent, never the payload content. A non-empty `degraded` is a partial load; surviving sections are still delivered and P0 always loads.

---

## Args

Cook supports three invocation modes, selected by the presence of flags and/or prose arguments:

| Mode | Condition | Auto-detect? | P0 loaded? | Cache participates? |
|---|---|---|---|---|
| `auto` | `/cook` (no args) | yes | yes (always) | yes (signals fingerprint) |
| `explicit-flags` | `/cook --security`, `/cook --react --nextjs` | no | **no** | yes (signals + flags fingerprint) |
| `explicit-prose` | `/cook refactor OAuth callback`, `/cook --react fix re-renders` | no | **no** | **no** |

**"Any explicit args"** (flags, prose, or both) is the single break-point for
P0 and auto-detection. The contract is "load exactly what I named."

The model does not parse these args. It passes the text after `/cook` to `cook_run.py --args '<text>'`; the script splits flags from prose (a token that starts with `--` is a flag until a bare `--`) and applies the rules below. `refs/protocol-explicit.md` holds the grammar for parsing by hand.

**Simple flags** are validated against `valid_flags()`, which strips any
`concern:` / `domain:` / `shelf:` prefix from every `routes_to` target in
`vocab/tag-vocabulary.json`. `cook_cache.py` computes this at runtime — never
from a hard-coded list.

**Sub-ref flags** use the format `--<domain>:<ref>`. `valid_domain_flags()`
derives the allowed domain part from `domain:*` targets in the vocab;
`valid_sub_flags(domain)` enumerates actual `.md` file stems under
`standards/<domain>/refs/` at runtime. Sub-ref flags load only the named ref
file — the domain SKILL.md does not auto-load.

**Co-loaded shelf.** `--ios` and `--macos` also load the shared `apple` shelf,
by the same bare-flag rule (`--ios:all` adds the full `apple` shelf). A sub-ref
flag alone (`--ios:testing`) adds nothing, and naming an `--apple` flag turns
the automatic add off. The map is `CO_SHELVES` in `cook_route.py`.

**`--global`** routes to `shelf:global` in the vocab, loading
`standards/global/SKILL.md` + every `standards/global/refs/*.md` (P0 +
all concern refs). It is the only explicit-mode path that loads the P0 floor.

**Cache-key extension.** For `explicit-flags` invocations the fingerprint basis
is extended to `(signals, sorted(flags))`. Auto-mode entries (no flags) keep
their byte-identical basis, so existing cache entries remain valid after the
upgrade with no flush. Flag-only invocations with the same flags on the same
signal surface hash to the same fingerprint; different flags on the same surface
produce distinct entries. Prose is deliberately excluded from the key: there is
no way to compute a deterministic key from prose without either requiring
verbatim string equality (rephrasings miss) or normalising with an LLM (which
defeats the cache's core guarantee that a hit never wakes the model).

---

## Skills

| Skill | Description |
|---|---|
| cook | Entry-point orchestrator: cache-first routing, classification, and payload compilation. |
| global | Universal P0 rules that apply to every task: the one home for cross-language security (untrusted input, injection, output encoding, secrets, logging, access control), error handling and change quality. Concern refs (API design, error handling, security, auth, crypto, CI/CD, AI features, error monitoring, feature flags, event tracking) are loaded on top by cook. |
| flutter | Flutter/Dart UI standards covering widgets, state management, navigation, architecture, performance, and testing. |
| dart | Dart 3.x language standards: null safety, patterns, sealed classes, records, class modifiers, naming, immutability, collections, async, and import organisation. |
| swift | Swift 6.2+ language standards: optionals, error handling, strict concurrency (actors, Sendable, @MainActor), value types, protocols/generics, ARC, naming, and access control. Language-only; pairs with ios and macos for platform concerns. |
| apple | Shared Apple-platform standards for iOS, iPadOS and macOS: SDK baseline, SwiftUI app structure and Observation state, Keychain, permissions and privacy manifests, sign-in and transport security, signing secrets, Liquid Glass, accessibility, localization and formatting, SwiftData/Core Data. Co-loads with ios and macos. |
| ios | iOS/iPadOS app development standards: scene lifecycle and the iOS 27 SDK rules, navigation and sheets, iPad and foldable adaptivity, UI components, background work, push, Live Activities and widgets, tracking and accounts, App Store distribution, and UI testing. Scoped to iOS/iPadOS only; shared Apple rules live in apple. |
| macos | macOS app development standards: Apple-silicon architectures, AppKit bridging, scenes, windows, menus and menu bar apps, App Sandbox and TCC, hardened runtime, Developer ID signing and notarization, Mac App Store and Sparkle distribution, XPC and login items. Scoped to macOS only; shared Apple rules live in apple. |
| nextjs | Next.js 16.x App Router standards: RSC boundaries, server data access, async route APIs, Server Actions, rendering/cache strategy, and Pages Router awareness. |
| react | React 19.x + React Compiler standards: hook rules, component structure, prop typing, and boundary safety for non-Next.js projects. |
| css | Lightweight, principle-driven CSS presentation-layer standards — the SKILL favours judgment over rigid rules: six battle-tested principles (low specificity, scope by default, tokenize, Flexbox/Grid, platform-first, compose over override) + a minimal accessibility/security floor, with depth (architecture, layout, theming, performance, accessibility, tailwind, tooling, security) pushed to on-demand refs. Co-loads with framework shelves. |
| typescript | TypeScript 7.x language standards (6.x API kept for tools): type safety, narrowing, modules, and parsing untrusted data. |
| nodejs | Node.js runtime standards: promise and error lifecycle, event-loop safety, graceful shutdown, streams/backpressure, Buffer safety, runtime pinning, installs, env loading, and native TypeScript execution. |
| database | Database standards for schema, migration and query design on any SQL engine, one engine ref each for PostgreSQL, MySQL and SQLite, and Redis caching. |
| vue | Vue 3 component standards: injection, server rendering, props reactivity, cleanup, one-way data flow, with refs for state, routing, tooling and tests. |
| electron | Electron main-process, preload, packaging and update standards. |
| tauri | Tauri 2 standards: command exposure, capabilities, scopes, remote pages, update keys and async commands. |
| supabase | Supabase platform standards: Row-Level Security, the anon/service_role key boundary, Postgres/Edge function security, Storage, Realtime, and the CLI migration workflow. Co-loads with database on Supabase Postgres work. |
| graphql | GraphQL schema design and resolver standards: authorization, nullability, DataLoader batching, operation limits, schema evolution, inputs and payloads. |
| cloudflare | Cloudflare Workers platform standards: tool choice (Wrangler or cf), secrets, request isolation, background work, data store guarantees (KV, D1, Queues, Durable Objects), compatibility dates and tests. |
| rust | Rust standards: failures, input checks, secrets, ownership, dependencies and tests, with refs for async, unsafe code and public library APIs. |
| kotlin | Kotlin standards: null safety, errors, data, secrets, types and build files, with refs for coroutines, tests and servers. |
| android | Native Android standards: saved state, storage, background work, permissions and layout, with refs for Compose, security, builds and Play Store rules. |
| bash | Shell script standards for Bash and POSIX sh: deletes, untrusted input, secrets, error handling, temporary files, locks and portability. |
| kubernetes | Kubernetes standards for manifests, Kustomize and Helm charts: container hardening, secrets, RBAC, probes, selectors, resources, images and API versions. |

---

## Vocabulary

| File | Role |
|---|---|
| `vocab/intent-vocabulary.json` | Exhaustive list of valid intent labels. Classification is constrained to this set. |
| `vocab/tag-vocabulary.json` | Canonical tag set. Each tag carries a `routes_to` field (`concern:*` or `domain:*`) that drives routing. Tags not in this file are dropped at canonicalization. |

---

## Scripts

| Script | Role |
|---|---|
| `scripts/cook_run.py` | Single-call entry point. Runs lookup, classify, route, compile, cache write and telemetry in one process; owns `--args` parsing, `--resume`, `--show-skills` and `--explain`. |
| `scripts/cook_route.py` | Skill-list rules (auto routes with `_INDEX.md` pattern and keyword matching; explicit-flag path list) and the `explain` reasons. Shared with `tests/routing_parity.py`. v1.12.0: `STACK_SHELVES` (allow-listed stack shelves read in place) and `project_copies` / `drop_project_copies` (skip a shelf the project already holds). v1.13.0: `touches_kubernetes`, `touches_cloudflare`, `cypress_only`. v1.14.0: `db_engines` and `fit_engine_files` (load the engine file the evidence names; none when unknown), `app_domains` (Vue, Electron and Tauri judged per file) and `skip_tags` (tags the touched files rule out, such as React in a Vue package). v1.15.0: `sdk_concerns` (a touched file that uses a flag or analytics SDK loads that concern). v1.15.3: `other_language` (Rust, Go and other non-web files rule web tags out) and `without_next` (an `app/` or `pages/` folder means Next.js only where a package uses it, or none is known). |
| `scripts/cook_cache.py` | Implements the resolver (file-derivation cascade, fingerprint, lookup), cache writer (atomic tmp+rename, checksum stamps), and `heal` sub-command (degraded-flag reconciliation). |
| `scripts/cook_compile.py` | Deterministic compiler: dedup, layer bucketing, frontmatter stripping, concatenation, degraded tracking. No LLM involvement. |
| `scripts/check_index_routes.py` | CI / pre-commit validator. Fails the build if any `_INDEX.md` route target points at a missing file — upstream prevention for broken routing. |
| `scripts/cook_telemetry.py` | Optional usage log (`enable` / `disable` / `status` / `record`). Off by default; stores `telemetry/telemetry.json` under the cook root. `record` is a silent no-op when disabled and never fails a fire. |
| `scripts/cook_stack.py` | Project setup (v1.7.0; parts in v1.8.0). `setup` finds the repo's parts (one at the root for most projects), detects each part's stack or builds a custom one through `cook_detect`, prints a dry-run plan, and with `--apply` copies or layers configs, installs the security floor, appends `.gitignore` lines, merges cook's hooks into `.claude/settings.json`, installs packages, backs up changed files and writes `.cook/stack.lock.json`. `status`, `update` and `remove` read that lock. Exit 2 means a decision is needed (stack, package manager, a part's stack via `--part ROOT=stack\|custom\|skip`). v1.9.0: the dry run prints one table per part (from `cook_pieces`) before the file plan; choices come from `--off`, `--use-cook`, `--prefs`, `--choices` or the custom menu (`--custom --menu --json`); the lock is `lockVersion` 2 (per part `setupMode`, `start`, `pieces`, `off`, `origin`, `guardFiles`, `issues`, `overrides`), and v1 locks still read. `status` refuses a custom stack made for another repo and says when a cook stack now fits a custom part. Does nothing when Heph already set the project up. |
| `scripts/cook_update.py` | Updates the installed cook itself (v1.15.4, `/cook --update`; `--check` only looks). Downloads the `main` tarball, compares version and files, then runs the downloaded `install.sh`, whose generated `RETIRED` list also removes files cook no longer ships. Refuses a git clone and never downgrades. Not the same as `cook_stack.py update`, which works on a project. |
| `scripts/cook_pieces.py` | The choose-your-stack model (v1.9.0). Pure: no commands, no writes. Splits every part into pieces (`types`, `lint`, `format`, `tests`, one `floor.<rule>` per security rule, `packages`, `packages.swap`, `gitignore`, `hook.pre`, `guard.configs`, `hook.post`, `hook.stop`, `skill`, `release`, `kit.<name>`), recommends a start (pre-built, custom or hybrid) with a one-line reason, fills each row's Choice (`ADD` / `KEEP` / `ASK` / `OFF` / `SKIP`), drops pieces whose needs are off, caps questions at 5 per setup, and renders the fixed-width table. Also builds the custom-mode menu and validates choices files. |
| `scripts/cook_detect.py` | Custom stacks (v1.8.0); mobile parts, harness reading and issue counts (v1.9.0). `find_parts` lists the repo's parts (root, top-level folders, `apps/*`, `packages/*`, `services/*` with a project file). `detect` maps a part's own tools (Make/Task targets, package.json scripts, Go, Cargo, pyproject tools) to command slots, deterministically. `prove` runs each candidate once and drops the ones that can't run, and counts the issues each one finds; tests are never run. v1.9.0: part kinds for Flutter, Dart, Swift (SwiftPM / Xcode), Android and React Native; a `format` slot; `prove_other` for typed commands; `read_harness` (the user's Claude hooks, formatter, commit and CI checks, instruction files); `floor_evidence` (ast-grep, when installed); `kit_suggestions` (mobile kits read from `kits/` and `standards/swift/refs/tooling.md`). |
| `scripts/cook_layer.py` | Layering for projects that already have configs (plan D2). Plans one-line, reversible extends (tsconfig `extends`, ESLint flat-config spread, Ruff `extend`; for Rust, a lint table at the end of `Cargo.toml` in new projects), skips the linter when another one is in place, and reports where the project is looser than cook and what cannot be layered. `plan` is pure; `apply` and `revert` are called by `cook_stack.py`. v1.9.0: `differences` ranks each looser setting as security, correctness, clash or style; `use_cook` / `apply_override` switch one to cook's value only on the user's say-so, with undo records `remove` replays. |
| `scripts/cook_hook.py` | Claude Code hook runner. Finds the project through `.cook/stack.lock.json`. `pre-edit` denies edits to `.cook/**` and protected configs; `post-edit` lints the edited file and runs the security floor on it; `stop` runs typecheck, lint and floor and only warns (never blocks). Output capped at 10 diagnostics. `hook_entries()` is the single source of the hook command text. Routes each edit to the deepest part that contains it. `repo_ids` / `same_repo` give the repo identity that keeps a custom stack to its own repo. v1.9.0: honours each part's `off` list (`hook.pre`, `guard.configs`, `hook.post`, `hook.stop`; `.cook/**` stays protected always), runs a `format` check at end of turn (report only), treats the user's own commands in hybrid parts like custom ones, and parses Dart, Flutter, Swift, SwiftLint, swift-format and Gradle output. v1.24.0 (Rust): denies an edit that changes the lint levels in `Cargo.toml`, reports newly silenced lints, and skips `cargo check` when Clippy runs. v1.25.0 (Kotlin): joins a part's Gradle checks into one run, reads the full Android Lint report, reports newly silenced checks, and treats a Gradle or ktlint run that checked nothing as skipped. |
| `scripts/cook_shell.py` | Shell script checks (ShellCheck, shfmt and the rules in `kits/shell/rules/`). Not a stack: `on` writes `.cook/shell.json` and the edit hooks, and `cook_hook.py` hands it each edited script first. Only problems missing from the last commit stop the agent. `cook_stack.py update` keeps it and `remove` takes it out. |
| `scripts/check_stacks.py` | Validates every `stacks/*/stack.json` (or given manifests) against `stacks/stack.schema.json`, plus on-disk checks the schema cannot express (referenced files exist, floor commands point at the floor config). |

---

## Tests

`python3 tests/run_all.py` runs every test suite and checker, in about a minute. It needs only Python and a full git clone with tags (some tests compare against v1.8.0); tests for a tool that is not installed skip themselves. Set `COOK_NET_TESTS=1` to add the tests that install packages. `tests/` is not installed with `/cook`. The stack proofs are separate: `node stacks/<name>/test.mjs`. GitHub runs the tests on every push and pull request (`.github/workflows/tests.yml`), and the web, Python, Go, Rust and Kotlin stack proofs when `stacks/` changes (`stacks.yml`).

`evals/` measures whether code written with cook is better than code written without it: 90 tasks in TypeScript, JavaScript and Python, scored without a model, with PASS, WARNING or FAIL at the end. See `evals/README.md`. It is not installed with `/cook`. GitHub runs `evals/run.py check` when `evals/` changes (`evals.yml`); that proves the tasks and runs no agent.

## Telemetry

An **opt-in, off-by-default** log of what cook fires. It observes only — it never
changes routing, loading, or the return envelope. `refs/telemetry.md` is the
protocol contract; `scripts/cook_telemetry.py` does the mechanical work.

- **State + storage** — a single JSON file, `telemetry/telemetry.json`, holding
  the `enabled` flag and the `records` array together, so state persists across
  fires. Gitignored and not shipped by the installer; created lazily.
- **Scope — local-first** — resolution prefers `<project>/telemetry/telemetry.json`
  (created by `--init`) over the global `<cook-root>/telemetry/telemetry.json`
  (peer to `.agent-skills/`). A repo that has been `--init`-ed keeps its own log
  and its cook calls record there; every other repo falls back to the global
  store. Every telemetry call takes `--project <dir>` for resolution; `--global`
  forces the install store. This mirrors the local-vs-global pref pattern.
- **Management flags** (Step 0, `refs/protocol-cook.md`) — `--init`, `--enable-telemetry`,
  `--disable-telemetry`, `--status` are intercepted before routing. Alone they
  run and terminate; combined with load args they run first, then the remaining
  args load normally. `--init` creates + enables the local store (idempotent).
  `--setup` runs `cook_stack.py setup` (dry run, `--stack`/`--pm`/`--part` passed through)
  and applies only on the user's yes. `--update` runs `cook_update.py` and ends the run.
- **Record step** (end of every run; `cook_run.py` does it itself) — best-effort `record` appends one entry per
  successful fire: `ts`, `intent` (a `vocab/intent-vocabulary.json` label),
  `prompt` (the raw task summary), `mode`, and `standards` (folder → the
  standards loaded within it, `SKILL` or `refs/<name>`). A no-op when disabled.
- **`--status`** — prints enabled state, total fires, time window, and ranked
  breakdowns by individual standard, folder, and intent.

---

## Refs

Each shelf's `SKILL.md` holds its Critical and Major rules; refs hold depth that loads only when a file pattern, content signal or keyword in the shelf's `_INDEX.md` matches. Shelves with a lint or analyzer kit keep it in `refs/tooling.md`.

### global

- `refs/api-design.md`: HTTP API contracts: verbs, status codes, pagination, versioning, repeated writes, rate limits and streams.
- `refs/error-handling.md`: Where errors are mapped, the error body, and which failures are logged as security events.
- `refs/security.md`: Web and API security depth beyond the injection, encoding, SSRF and secrets rules in `SKILL.md`.
- `refs/auth.md`: Authentication, sessions, CSRF, authorization and credential handling.
- `refs/crypto.md`: Algorithms, keys, encryption at rest and transport.
- `refs/cicd.md`: Vendor-neutral CI/CD pipeline rules.
- `refs/ai.md`: Code that calls AI models: prompts, tool calls, agents, retrieval (RAG) and MCP servers.
- `refs/monitoring.md`: Error monitoring: what is collected, scrubbing, one owner per error, sampling and releases, with a Sentry section.
- `refs/feature-flags.md`: Feature flags and experiments: access, client data, defaults, stable IDs, exposure, tests and cleanup, for any vendor.
- `refs/event-tracking.md`: Product analytics: consent before start (web and mobile), personal data, identity, correct counts and delivery, for any vendor.
- `refs/integrations.md`: Receiving and sending webhooks, and calling other services: signatures, duplicates, retries and deadlines.

### apple

- `refs/tooling.md`: Release build settings, the CI signing and notarization checks, accessibility audits and SwiftLint rules for Apple apps.

### ios

- `refs/navigation-and-ui.md`: Scene migration, navigation, presentation, adaptivity and iOS controls.
- `refs/background-and-notifications.md`: Background tasks and transfers, push, Live Activities, widgets and App Intents.
- `refs/privacy-and-accounts.md`: App Tracking Transparency, data protection, sign-in and account deletion.
- `refs/distribution.md`: Upload requirements, builds, TestFlight and App Review.
- `refs/testing.md`: iOS testing deltas: the test split, XCUITest, snapshots, the device matrix and launch metrics.

### macos

- `refs/windows-and-scenes.md`: Scene choice, window ownership, menu bar apps, commands and document apps.
- `refs/sandbox-and-tcc.md`: Entitlements, hardened runtime exceptions, TCC grant paths, code-signing gotchas and XPC.
- `refs/distribution.md`: Signing order, notarization, the Mac App Store, Sparkle and packaging.

### swift

- `refs/concurrency.md`: Depth for `Sendable` design, isolation and Swift 6 migration.
- `refs/interop.md`: C, Objective-C and CoreFoundation bridging: ownership, nullability and pointer lifetime.
- `refs/testing.md`: Framework choice (Swift Testing vs XCTest) and writing tests.
- `refs/tooling.md`: Copy-ready SwiftLint and swift-format config, compiler settings (per-group warnings-as-errors), dependencies and CI.

### flutter

- `refs/architecture.md`: Layer and dependency-injection rules for projects that already separate layers.
- `refs/cicd.md`: Flutter-specific build and release steps.
- `refs/localization.md`: `gen-l10n` (ARB files) and `easy_localization` detail.
- `refs/navigation.md`: go_router, auto_route and GetX routing rules.
- `refs/networking.md`: Dio and Retrofit clients, interceptors and DTOs.
- `refs/notifications.md`: Push messages with `firebase_messaging` and local notifications.
- `refs/state-management.md`: BLoC, Cubit and Riverpod rules.
- `refs/testing.md`: Widget, bloc and golden tests.

### dart

- `refs/testing.md`: Unit-test rules for Dart and Flutter code.
- `refs/tooling.md`: The `analysis_options.yaml` lint kit for Dart and Flutter, the commands to run and the rules they enforce.

### nextjs

- `refs/app-router.md`: Routes, error handling, Route Handlers, runtime choice and self-hosting.
- `refs/pages-router.md`: Legacy `pages/` apps only.
- `refs/rendering-and-caching.md`: Cache directives, invalidation and streaming.
- `refs/security.md`: Deployment and header security.
- `refs/styling-and-optimization.md`: Placement rules for CSS, fonts, images, metadata and bundle size.
- `refs/testing.md`: Next.js-specific test setup.
- `refs/tooling.md`: Build, lint, Node, Docker, bundling and the upgrade protocol.

### react

- `refs/component-patterns.md`: Decision rules for reusable component APIs.
- `refs/hooks.md`: Reusable custom hooks and external subscriptions.
- `refs/performance.md`: Slow pages and re-render work.
- `refs/security.md`: Third-party content and HTML sinks.
- `refs/state-management.md`: Context, Zustand, Redux Toolkit, TanStack Query and URL state.
- `refs/testing.md`: Testing Library and MSW tests.
- `refs/tooling.md`: Build setup; the lint and type-check kit is the web stack (`stacks/web/`).

### css

- `refs/architecture.md`: Cascade layers and selector strategy.
- `refs/layout.md`: Container queries, logical properties, viewport units, breakpoints and Baseline tiers.
- `refs/theming.md`: Tokens, dark mode, colour syntax and `@property`.
- `refs/performance.md`: Fonts, the render-blocking path and `will-change`.
- `refs/accessibility.md`: Recipes behind the accessibility floor in `SKILL.md`.
- `refs/tailwind.md`: Tailwind authoring beyond the `SKILL.md` rules.
- `refs/tooling.md`: Setup for the Stylelint and Baseline checks, the build pipeline and Sass.
- `refs/security.md`: CSS that crosses a trust boundary: user-authored styles, third-party stylesheets and values from input.

### vue

- `refs/state-and-routing.md`: Pinia stores, Vue Router guards and params, and data fetching.
- `refs/tooling.md`: `vue-tsc`, `eslint-plugin-vue`, ast-grep on `.vue` files and component tests.

### typescript

- `refs/cypress.md`: Cypress tests: reading secrets by version, `cy.session`, intercepts, waiting and selectors.
- `refs/security.md`: TypeScript traps when parsing untrusted data, with Zod 4.
- `refs/testing.md`: Vitest test patterns (Jest equivalents noted).
- `refs/tooling.md`: Copy-ready `tsc`, ESLint and Vitest setup.

### nodejs

- `refs/api.md`: Express, Fastify, Hono, NestJS and tRPC, and sharing API types with clients. Also loads without the shelf when a touched file imports one.
- `refs/runtime-safety.md`: Shutdown, HTTP server hardening and Docker for long-lived Node services.
- `refs/tooling.md`: Modules, Node 26 changes, the permission model and the lint rules to enable.

### database

- `refs/postgresql.md`: PostgreSQL only: live-table migrations (`CONCURRENTLY`, `NOT VALID`), roles, transaction-mode poolers, RLS outside Supabase, hardening, types, SQL traps and version-gated features.
- `refs/mysql.md`: MySQL 8.4 and 9.7: online schema changes, lock waits, deadlock retries, upserts and types, with MariaDB and PlanetScale exceptions.
- `refs/migrations.md`: The expand-contract recipe, for every engine.
- `refs/sqlite.md`: Server-side SQLite: table rebuilds, write locks, connection settings, backups, D1 and Turso.

### supabase

- `refs/rls.md`: Table grants and Row-Level Security: the full migration pattern and its cases.
- `refs/keys-and-clients.md`: Publishable and secret key boundaries and client setup.
- `refs/edge-functions.md`: Edge Functions on Deno: auth, secrets and the publicly invokable default.
- `refs/migrations.md`: The Supabase CLI workflow and version-controlled SQL.
- `refs/tooling.md`: The checks that enforce the Supabase rules (advisors, lint, database tests).

### graphql

- `refs/schema-design.md`: Connections and cursors, error patterns, and deprecation.
- `refs/security.md`: Operation limits, rate limiting, introspection and trusted documents.
- `refs/tooling.md`: graphql-eslint, graphql-inspector, a schema registry, codegen, and resolver and DataLoader tests.
