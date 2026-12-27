<div align="center">

<pre>
 ██████╗ ██████╗  ██████╗ ██╗  ██╗
██╔════╝██╔═══██╗██╔═══██╗██║ ██╔╝
██║     ██║   ██║██║   ██║█████╔╝ 
██║     ██║   ██║██║   ██║██╔═██╗ 
╚██████╗╚██████╔╝╚██████╔╝██║  ██╗
 ╚═════╝ ╚═════╝  ╚═════╝ ╚═╝  ╚═╝
</pre>

<img src="./asset/readme.jpeg">

# 🧠 Cook

__Optimising the vibe in vibecoding.__

<p>
<a href="LICENSE.md"><img src="https://badgen.net/badge/license/MIT/blue" alt="License"></a>
<img src="https://badgen.net/badge/domains/25/8B5CF6" alt="domains">
<img src="https://badgen.net/badge/concerns/11/orange" alt="concerns">
<a href="https://github.com/ndisisnd/cook/commits/main"><img src="https://badgen.net/github/last-commit/ndisisnd/cook" alt="last commit"></a>
</p>

<p>
<a href="#installation">Install</a> ·
<a href="#how-it-works">How it Works</a> ·
<a href="#faq">FAQ</a> ·
<a href="llms.txt">llms.txt</a>
</p>

<sub><b>AI agents / LLMs:</b> read <a href="llms.txt"><code>llms.txt</code></a>.</sub>

You've got brilliant ideas (that definitely are original and unique). You set up Claude Code, crack your joints, and fire up your favourite IDE (VSCode). You ask Claude, politely, to write the code for this feature that you believe is game-changing. 

*But wait, how do you know that Claude is writing... right?*

With little to zero software engineering knowledge, expertise, and skills, you can now outsource the blood, sweat, and tears of learning discrete mathematics, algorithms, and programming languages to this simple skill: `/cook`. Now, your coding agent can write the highest-quality code.

</div>

<!-- mkpub:release v1.16.0 -->
> [!NOTE]
> **🚀 New in v1.16.0 · Complete API rules**
>
> Everyday API requests now load the right rules: repeated requests, rate limits, webhooks and safe retries. Express, Fastify, Hono, NestJS and tRPC get their own guide.
> Update with `/cook --update` · before v1.15.4, run `curl -fsSL https://raw.githubusercontent.com/ndisisnd/cook/main/install.sh | bash` · [Release notes](RELEASES.md)
<!-- /mkpub:release -->

___

`cook` is the knowledge layer. Before your coding agent starts planning or writing code changes, ask it to fire up `cook`. The skill checks your codebase, searches the most relevant coding references, compresses them, and outputs to your coding agent ready to be used.

Every run is saved — if the code changes are on the same programming languages, matches file extensions (e.g. `.tsx`), or similar types (e.g. creating a component), `cook` won't call the entire library of references again but simply refers to a cache of existing runs so it's faster and cheaper.

## Installation

Run this in your terminal:

```bash
curl -fsSL https://raw.githubusercontent.com/ndisisnd/cook/main/install.sh | bash
```

This installs cook to `~/.claude/skills/cook/`. To install somewhere else:

```bash
COOK_DIR=/path/to/destination bash install.sh
```

**Requirements:** `curl`, `tar`, `python3`

## How it Works

```mermaid
flowchart TD
    invoke["<b>/cook</b><br/>file paths · prose · git context"]
    fp["<b>Fingerprint</b><br/>hash the raw signals"]
    cache{"cache hit?"}
    classify["<b>Classify intent</b><br/>feature · bug · refactor …"]
    route["<b>Route</b><br/>match concerns + domains"]
    load["<b>Load rules</b><br/>global P0 → concerns → domains"]
    compile["<b>Compile</b><br/>stitch into one payload"]
    invoke --> fp --> cache
    cache -->|hit| compile
    cache -->|miss| classify --> route --> load --> compile
```

Your coding agent runs **one script call**, `scripts/cook_run.py`. The script does every stage below in a single process, so the agent reads a short protocol and makes one tool call instead of five or six.

1. **Ask your coding agent to invoke `/cook`:** `cook` will check file paths, prose descriptions, git context.
2. **Build a fingerprint:** the raw signals (files, frameworks) are hashed and checked against the cache. A match goes straight to the stored payload, unless the task text names a shelf the cached payload lacks (for example "React" on a lone `.ts` file); then the entry is rebuilt for this task.
3. **Classify intent:** if it's a miss, `cook` matches the signals against the tag vocabulary, then routes to the relevant domain and concern standards. Only when nothing resolves does the script stop with `needs_llm: true`; the agent then picks canonical tags and calls `cook_run.py --resume <fingerprint> --tags <list>` (the only two-call path).
4. **Load global rules**: Global rules are always loaded first (e.g. SOLID principles, DRY, security) — no exceptions, regardless of cache state.
5. **Load concern rules**: Concern rules are cross-cutting rules like security, error handling, performance, and API design. 
6. **Load domain rules**: Domain rules for your programming language are loaded. Multiple domains can match at once.
7. **Cache the result**: The routing decision and the finished payload are written to cache so the next identical surface hits instantly. 
8. **Compile and output**: A Python compiler stitches all the loaded rule files into one markdown blob for your agent to ingest. The agent receives a small JSON envelope with the payload path. `cook` ends here!

The agent's protocol text is small: `SKILL.md` (about 1 KB of instructions) plus `refs/protocol-cook.md` when `/cook` carries args. The old step-by-step flow stays in [`refs/protocol-manual.md`](refs/protocol-manual.md) for humans who want to run each stage by hand.

### Usage

You can invoke `/cook` with explicit flags or prose to control exactly what gets loaded.

#### Flags

_Refer to [FLAG_LIST.md](FLAG-LIST.md) for the full list of flags_

The `--flag` namespace is derived from `vocab/tag-vocabulary.json` and may grow as the vocabulary grows. Treat this list as a snapshot; the vocab file is the source of truth.

**Shelf (1):** `--global` — loads `standards/global/SKILL.md` + all 11 concern refs (P0 + full concern set). Use when you want the global floor without auto-detection.

**Concerns (11):** `--security`, `--auth`, `--crypto`, `--api-design`, `--error-handling`, `--cicd`, `--ai`, `--monitoring`, `--feature-flags`, `--event-tracking`, `--integrations` — each loads one ref from `standards/global/refs/`; no P0. Architecture, performance and debugging rules now live in the always-loaded `standards/global/SKILL.md`.

**Domains (25):** `--react`, `--nextjs`, `--vue`, `--css`, `--flutter`, `--dart`, `--swift`, `--apple`, `--ios`, `--macos`, `--typescript`, `--nodejs`, `--database`, `--supabase`, `--graphql`, `--python`, `--go`, `--rust`, `--kotlin`, `--android`, `--bash`, `--electron`, `--tauri`, `--cloudflare`, `--kubernetes` — loads the domain `SKILL.md` plus every ref with no file pattern in its `_INDEX.md` (always loads) and the refs whose file pattern matches the files the task touches (`--path`, else the git diff). With no file signals it loads the full shelf and the envelope says `fallback_reason: "no_file_signals"`. With prose, keyword matches are added. `--ios` and `--macos` also load the shared `--apple` shelf the same way (`--ios:all` adds the full `apple` shelf).

**Full shelf:** `--<domain>:all` (for example `--react:all`) loads the `SKILL.md` and every ref of that domain, whatever the files.

**Sub-ref flags:** `--<domain>:<ref>` (`all` is reserved for the full shelf) loads a single ref from a domain shelf without loading the domain SKILL.md. The `ref` is a file stem under `standards/<domain>/refs/`. Pair it with the bare domain flag to add the SKILL.md floor + only the named ref (the full shelf is suppressed): `--react --react:hooks` → `standards/react/SKILL.md` + `standards/react/refs/hooks.md` only. Name several sub-refs to pick a wider subset: `--react --react:hooks --react:state-management`.

Your agent does not parse these flags. It passes the text after `/cook` to `cook_run.py --args '<text>'`, and the script splits flags from prose, rejects unknown flags, and picks the files. [`refs/protocol-explicit.md`](refs/protocol-explicit.md) holds the grammar for anyone parsing by hand.

#### Why did that file load?

Add `--explain` to `cook_run.py` to see the reason for every file. The envelope gains an `explain` object: for each loaded file, the route tag and matched alias, the `_INDEX.md` file pattern or keyword, or the flag that loaded it; for each file in the same shelf that did not load, why not. Nothing else in the envelope changes.

In auto mode a shelf can name core refs in its `_INDEX.md` (`Core refs (auto mode): ...`). They load whenever the domain routes, with no keyword needed: typescript loads `global/error-handling`. React has no core refs since v1.6.0; its critical hook, performance and security rules live in `react/SKILL.md`.

A pipeline compiles one payload and hands subagents its path. A subagent reads only the sections it needs with `python3 scripts/cook_compile.py slice --payload <path> --section "<header|rel>"`; the envelope `sections` list gives the names and sizes. See `refs/payload-reuse.md`.

```bash
python3 scripts/cook_run.py --project . --task "add a POST /orders route" --explain
```

#### Examples

| Invocation | What loads |
|---|---|
| `/cook` | Auto-detect from git + manifests; loads global P0 + matched concerns + matched domains |
| `/cook --global` | `standards/global/SKILL.md` + all 11 concern refs; no auto-detection |
| `/cook --security` | `standards/global/refs/security.md` only; no P0 |
| `/cook --react --nextjs` | Both shelves in full; no P0 |
| `/cook --ios` | `standards/ios/SKILL.md` + `standards/apple/SKILL.md` + the refs the files match; no P0 |
| `/cook --react:hooks` | `standards/react/refs/hooks.md` only; no SKILL.md, no P0 |
| `/cook --react --react:hooks` | `standards/react/SKILL.md` + `standards/react/refs/hooks.md` only |
| `/cook --react fix re-renders in the dashboard` | `standards/react/SKILL.md` + only the refs the LLM picks from `react/_INDEX.md`; no P0, no cache |
| `/cook refactor the OAuth callback` | LLM scans every `_INDEX.md` and loads matching refs across the whole library; no P0, no cache |
| `/cook --notarealflag` | Error — non-zero exit, usage printed with the full valid flag list, nothing loaded |

**P0 trade-off:** any explicit flag or prose argument skips the global P0 floor — the contract is "load exactly what I named." Use `--global` to opt back in explicitly. Default `/cook` keeps the floor.

#### Telemetry (optional)

Cook can keep an opt-in log of what it fires. It's **off by default** and never changes what loads.

```bash
cook --init                # initialise a LOCAL store for this repo (creates + enables)
cook --enable-telemetry    # start logging (local store if inited, else global)
cook --disable-telemetry   # stop logging (records are kept)
cook --status              # print stats to the console
```

When enabled, each successful fire appends one record — the intent, the raw prompt, and the standards extracted (folder → the standards loaded within it) — to `telemetry/telemetry.json`. `cook --status` reports the total fire count and ranked breakdowns by individual standard, folder, and intent.

**Scope is local-first.** Run `cook --init` inside a repo to give it its own log at `<repo>/telemetry/telemetry.json` — that repo's cook calls then record there. Any repo you haven't initialised falls back to the global store under the cook install dir (alongside the cache). Both are gitignored and never shipped by the installer; they're purely local. Add `--global` to any telemetry command to force the global store.

## Available Standards

| Standards | What's covered | 
| --- | --- |
| Global | Universal rules loaded on every task, and the one home for cross-language security: untrusted input, injection, output encoding, secrets, logging, access control, error handling and change quality. Concern refs add depth for API design (repeated writes, rate limits, streams), webhooks and calls to other services, error handling, security (XSS, CSP, SSRF, uploads, supply chain), auth, cryptography (AEAD, key rotation, TLS), CI/CD, AI features (prompts, tool calls, agents, RAG, MCP servers), error monitoring, feature flags and experiments (safe defaults, access, exposure), and event tracking (consent, personal data, correct counts). Reviewed against OWASP, NIST and IETF guidance; targets OWASP Top 10 2025 and NIST SP 800-63B-4 |
| CSS | Deliberately lightweight, principle-driven presentation-layer standards — CSS is styles, not correctness-critical, so the SKILL favours judgment and consistency over rigid rules: six battle-tested principles (keep specificity low, scope by default, tokenize, lay out with Flexbox/Grid, use the platform, compose over override) plus a minimal accessibility/security floor. Depth lives in on-demand refs: architecture (`@layer`, methodology, `@scope`), layout (Grid/subgrid/container queries/logical properties), theming (custom properties, `oklch()`/`light-dark()`), performance (compositor animation, `content-visibility`, fonts), accessibility, tooling (Stylelint/PostCSS/Sass), security, and Baseline Widely Available features, and a **TailwindCSS** sub-standard (v4 `@theme`, `cn()`/`tailwind-merge`, `cva`). Co-loads with the framework shelves |
| Dart | Dart 3.14 language correctness: null safety, sealed classes, records and patterns, class modifiers, async and naming, plus an `analysis_options.yaml` lint kit (`lints` 6.1, `flutter_lints` 6.0) and testing (mocktail, fake_async) |
| Database | Rules that hold for every SQL engine (migrations, constraints, pagination, transactions) plus Redis/Valkey caching. Each engine then has its own file: PostgreSQL 15+ (poolers, RLS outside Supabase, `NOT VALID`, `CONCURRENTLY`), MySQL 8.4/9.7 (online schema changes, deadlock retries, MariaDB and PlanetScale exceptions) and server-side SQLite (table rebuilds, write locks, backups, D1). cook works out the engine from the task and the project. When it cannot, it loads only the shared rules and says so |
| Vue | Vue 3: template and link injection, server-rendering data leaks, props that silently lose reactivity, stale requests, one-way data flow, plus refs for Pinia, Vue Router, data fetching, type checking and component tests. Vue 2 projects do not load it |
| Electron | Main process, preload scripts, packaging and updates: isolation settings, narrow preload APIs, message checks, navigation and permission limits, custom protocols, signing and fuses, and a table of replaced APIs. React rules load only for the UI files |
| Tauri | Tauri 2: listing and granting the app's own commands, argument checks in Rust, remote pages, file and shell scopes, update keys, content security policy and async commands. Covers Tauri's Rust code only, not Rust in general |
| Flutter | Flutter 3.50: widgets and lifecycle, security, error handling with a sealed `Result` type, state management (BLoC/Cubit/Riverpod), navigation (go_router, auto_route), networking (Dio), notifications, localization, CI/CD, and widget, bloc and golden tests. Uses the project's own design tokens and helpers rather than named house-style classes |
| GraphQL | Authorization on every resolver, nullability, DataLoader batching, operation limits, schema evolution, inputs and payloads, plus a tooling kit (graphql-eslint, graphql-inspector, codegen) |
| Cloudflare | Workers, KV, D1, R2, Queues and Durable Objects, for both Wrangler and the newer `cf` tool: secrets, request isolation, background work, what each data store guarantees, compatibility dates and tests |
| Kubernetes | Plain manifests, Kustomize and Helm charts: container hardening, secrets, least-privilege access, probes, live selectors, resources, image tags and retired APIs. Recognised by what a YAML file contains, so CI and Compose files do not load it |
| Apple | Rules shared by iOS, iPadOS and macOS apps (Xcode 27): SDK baseline, SwiftUI app structure and Observation state, Keychain, permissions and privacy manifests, sign-in and transport security, signing secrets, Liquid Glass, accessibility, localization and formatting, SwiftData/Core Data, plus release and CI signing checks. Loads with every iOS or macOS task |
| iOS | Native iOS/iPadOS app development: scene lifecycle and the iOS 27 SDK rules, navigation and sheets, iPad and foldable adaptivity, UI components, background work, push, Live Activities and widgets, tracking and accounts, App Store distribution, and UI testing. iOS-only; shared Apple rules live in Apple |
| macOS | Native macOS app development: Apple-silicon architectures, AppKit bridging, scenes, windows, menus and menu bar apps, App Sandbox and TCC, hardened runtime, Developer ID signing and notarization, Mac App Store and Sparkle distribution, XPC and login items. macOS-only; shared Apple rules live in Apple |
| Next.js | Next.js 16.5 App Router and Pages Router: Server/Client Components, data fetching, Cache Components and caching, `proxy.ts`, Server Actions, security, performance, and testing |
| Node.js | Node.js 26 LTS runtime safety: event loop, streams, backpressure, graceful shutdown, async error handling, native TypeScript execution, `--env-file`, permission model, `node:` imports, and logging |
| React | React 19.3 and React Compiler: component patterns, hooks (`useEffectEvent`), state management (Zustand/Redux/TanStack Query), performance, security (XSS/CSP), testing (RTL/MSW/Vitest), and tooling (Vite 8) |
| Python | The python stack's own rules, served to every Python task with or without setup: dependencies through the package manager, typed empty containers, timeouts on every network call, settings through one typed class, safe re-runnable scripts and offline tests, plus refs for FastAPI, data work (Polars, pandas, NumPy, DuckDB) and the Anthropic SDK. A project that ran setup keeps its own copy, and cook does not load it twice |
| Go | The go stack's own rules, served to every Go task with or without setup: errors and nil, contexts and deadlines, goroutines that always stop, shared slices and maps, file access, tests, and a table of current Go forms by version, plus refs for HTTP services with JSON and for databases. A project that ran setup keeps its own copy |
| Rust | Failures and panics, untrusted input, secrets, silenced checks, ownership, dependencies, command-line tools, tests, and a table of current forms by version, plus refs for async and tokio, `unsafe` and C interfaces, and public library APIs. In a Tauri app it loads beside the Tauri rules |
| Kotlin | Null and Java values, errors and cancellation, untrusted data, secrets, silenced checks, types, build files, and a table of current forms by version, plus refs for coroutines and Flow, tests, and servers (Spring and Ktor). Loads beside the Android rules in an Android app |
| Android | Native apps: state that survives, stored data, background work, permissions, layout, and a table of current forms, plus refs for Compose, security, builds and R8, and Play Store and target version rules. Recognised by the file, so "on Android" in a web or Flutter project does not load it |
| Shell scripts | Bash and `sh`: safe deletes, outside data, secrets, checks that cannot pass by accident, what `set -e` misses, temporary files, locks and file names, plus a ref for Mac, Linux and `sh` differences. Recognised by extension or first line, so scripts without an extension count and zsh does not |
| Supabase | Table grants and RLS policies, publishable vs secret key boundaries (legacy anon/service_role retire early 2027), Postgres and Edge Functions, Storage, Realtime, the CLI v3 migration workflow, and the checks that enforce them (`supabase db advisors`, `db lint`, database tests) |
| Swift | Swift 6.2+ language correctness: optionals, error handling, strict concurrency (actors, Sendable, @MainActor), value types, protocols/generics (some/any), ARC, naming, access control, plus testing (Swift Testing), a tooling kit (SwiftLint, swift-format, per-group warnings-as-errors), and C/Obj-C interop |
| TypeScript | TypeScript 7.x (6.x API kept for tools): type safety, narrowing, modules, parsing untrusted data (Zod 4), tsconfig and ESLint tooling, and Vitest setup |

## Set up a project

cook can set up a project's checking tools for you: the type checker, the linter, and a small set of security rules. After setup, your coding agent gets those checks automatically while it works. You do not have to remember to run them.

Setup is a conversation you steer, not a package you accept or refuse whole. cook reads the project first, recommends what to add, and you take all of it, some of it, or none of it.

**How to start.** Type `/cook --setup`, or ask your agent to "set up this project with cook". You can name the stack or package manager up front: `/cook --setup --stack web --pm pnpm`. In a repo with several parts, choose per folder with `--part backend=custom` (or `=web`, `=python`, `=skip`). cook's skill tells the agent to offer setup when you ask, or when a new project has no cook setup yet. It never sets anything up unasked.

### Choose your stack, piece by piece

Each stack is split into pieces: type checking, linting, formatting, tests, each security rule, packages, `.gitignore` lines, each hook, and the agent rules. The dry run shows one table per part, one row per piece:

```
api/  (python)   Recommended: hybrid — keep your Ruff + pytest, add type check and security floor

 #  Piece                           cook recommends     Yours today            Issues  Choice  Why
 1  types                           ty (strict)         —                              ADD     nothing checks types yet
 2  lint                            Ruff (cook rules)   Ruff (pyproject.toml)  12      KEEP    yours stays; 1 difference ↓
 5  floor.subprocess-needs-timeout  subprocess timeout  —                              ADD     jobs.py:12 has no timeout
 7  hook.post                       lint changed file   PostToolUse: ruff              ASK     you already lint on edit

 Differences worth your call (cook will not change these unless you say so):
 2a  lint: your pyproject.toml ignores Ruff S608 (SQL injection). cook recommends on.   [keep yours]
```

- **Choice** is `ADD` (cook adds it), `KEEP` (yours stays as it is), `ASK` (cook needs your call), `OFF` (you turned it off) or `SKIP` (cook can't do it here, with the reason).
- **cook reads the project first.** Its code, project files, tool configs, your Claude Code hooks, formatter, commit hooks (pre-commit, husky, lefthook) and CI workflows. Your agent also reads `CLAUDE.md` / `AGENTS.md` and passes on any tool preferences ("use Biome", "pnpm only"). A stated preference beats cook's default. cook never writes to those files.
- **cook recommends a starting point per part.** Pre-built (`web`, `python`, `go`, `rust`, `kotlin`) when the part fits, custom when it already has its own tools or no pre-built stack exists, hybrid when it has its own tools and a pre-built stack adds something they lack.
- **Existing issues.** The dry run runs each check once and counts what it would flag in today's code ("cook's rules would flag 214 issues: 180 from 3 rules"). Rules that flag a lot are pointed out as ones you might turn off. cook doesn't decide for you.

**Two modes.**

- **Recommended (default).** cook fills every row. You answer only the `ASK` rows (at most about 5), and "take the recommendation" is always the first answer. Then you approve.
- **Custom** (`/cook --setup --custom`, or "let me choose"). Your agent walks you through a menu, a few questions at a time: which parts, the starting point, a tool for each piece (yours, cook's, "Other" with your own command, or off), each security rule, each hook. Nothing is pre-ticked, but cook's pick is marked on every question. "Use the recommendation for the rest" is always on offer. Choices can also be written by hand as a JSON file and passed with `--choices`, which works without an agent and in CI. A part the file doesn't mention gets the recommended setup; write `"<part>": "skip"` to leave it out.

**Turning things off.** Any row can be off: `--off lint,hook.stop` for every part, or `--off api:hook.stop` for one. cook remembers it, `update` keeps it off, and `status` lists everything that is off, one line per part. A security rule is turned off only when you name it yourself (`--off api:floor.subprocess-shell-true`). Your agent never does it on its own, and `status` always shows it.

**Your setup wins.** Where your settings differ from cook's, yours stay. cook asks only when a difference matters: a switched-off security rule, a correctness check (such as `strict` off), or a clash (two linters, two formatters, two hooks doing the same job). Style differences (quotes, line length, import order) are listed with `status --differences` and never asked. If you say "use cook's" for one (`--use-cook <key>`), cook records your old value so `remove` puts it back. Two things that used to happen without asking now ask first: the TypeScript 6 alias swap for ESLint, and adding a cook hook next to one of yours that does the same job. Guarding your own lint configs from the agent is now its own row, on by default, that you can turn off.

### What setup does

- **Picks the stack.** cook ships five stacks today. `web` is TypeScript 7, React 19.3, Vite 8, Vitest 5, Playwright and ESLint 10. `python` is uv, Ruff, ty, pytest and ast-grep, on Python 3.14 or later. `go` is go vet, golangci-lint v2 (with gosec and the HTTP and SQL linters on), go test, govulncheck and ast-grep, on Go 1.26 or later. `rust` is Clippy, rustfmt, cargo test, cargo-deny and ast-grep, on Rust 1.85 or later. `kotlin` covers Android apps and Kotlin servers: the Kotlin compiler, Android Lint, ktlint, Gradle test and ast-grep, on Java 17 or later. cook detects which one fits from the project's files. If it can't tell, it asks.
- **Shows a plan first.** Every run is a dry run by default. It lists each file it would add or change, the lines it would append, the packages it would install, and the hooks it would add. Your agent shows you this plan. Nothing changes until you say yes.
- **Checks uv first (Python).** If uv is missing or older than the stack needs, setup stops before changing anything and tells you to run `uv self update`.
- **Adds security rules built from your code.** Besides the rules every project gets, a stack can hold rules for risk areas only some projects have: HTML templates, JWT tokens, CORS, an ORM. Setup scans the code once. When it finds the area (usually an import), it adds the matching rule as one more security row, with the line that triggered it. Like every security rule, you can turn it off. The Go stack has four today.
- **Checks the Go tools first (Go).** The Go stack installs nothing: `go.mod` stays yours, and `go`, `golangci-lint` and `ast-grep` must already be installed. If one is missing or too old, setup stops before changing anything and says how to install it.
- **Checks the Rust tools first (Rust).** The Rust stack installs nothing either, and never downloads another Rust version for you. It needs Rust with Clippy and rustfmt, plus `ast-grep`. `cargo-deny` is optional. Clippy and `cargo test` run the project's own build code, and so does the check run during setup, so don't set cook up in a repository you don't trust.
- **Checks the Kotlin tools first (Kotlin and Android).** The Kotlin stack installs nothing and adds nothing to your Gradle build. It needs Java, `ast-grep`, and a Gradle wrapper or Gradle itself. `ktlint` is optional. An Android app is checked by Android Lint, which also compiles it; a server by the Kotlin compiler. If your build already runs ktlint, ktfmt, Spotless or detekt, cook runs those too. Gradle runs the project's own build code, also during setup, so the same trust warning applies. The first run can take minutes. A project with only Java code gets a custom setup.
- **Adds the tool configs.** In an empty project, cook copies its ready-made configs. In a project that already has its own configs, cook layers on top instead (see below). For a new Python project, cook looks at the layout: one package under `src/` keeps packaging on (the project is built and installed), while loose scripts turn it off. The plan says which.
- **Installs the tools** with the package manager the project already uses (npm, pnpm, yarn or bun, read from the lockfile; uv for Python). If there is no lockfile, it asks. When cook installs ESLint, it also swaps the project's `typescript` package for a TypeScript 6 compatibility alias that ESLint needs; `tsc` still runs TypeScript 7. When your project already has its own `typescript` package, the swap is an `ASK` row: cook asks first. Without ESLint there is no swap.
- **Adds missing `.gitignore` lines.** Lines already there are left alone.
- **Adds Claude Code hooks** to the project's `.claude/settings.json`, next to any hooks you already have.
- **Keeps a record** in `.cook/stack.lock.json`, plus a backup of every file it changed. That record is what makes undo possible.

### Projects that already have configs

cook never rewrites your configs. It puts its own settings in files it owns under `.cook/`, and adds one line to your config that pulls them in underneath. Your own rules sit on top and win.

- TypeScript: one `extends` entry in `tsconfig.json`.
- ESLint: one import plus one spread at the top of your flat config.
- Ruff: one `extend` line in `pyproject.toml`.
- Clippy (Rust): cook's lint table goes at the end of `Cargo.toml`, only in a new project (up to 1,000 lines of Rust, with no lint table of its own). A larger project keeps Clippy's defaults, because strict lints would report hundreds of old findings at once. The agent may edit the rest of `Cargo.toml`, but not the lint levels.
- ktlint (Kotlin): it checks each edited file only in a new project (up to 1,000 lines of Kotlin), or where your `.editorconfig` already has ktlint settings. Elsewhere it would report old formatting in every file the agent opens.

If you already use a different linter (Biome, oxlint, an old `.eslintrc`, flake8, pylint or black), cook does not add a second one. Type checking and the security rules still run.

Whatever linter you use, its config files are protected too, not just cook's. The plan lists them (for example `.oxlintrc.json`, `biome.json`, `.flake8`), and the agent is blocked from loosening them.

Setup also reports every place your project is looser than cook, so you can decide whether to tighten it.

**What can't be layered.** Some tools have no way to extend another config. For those, cook writes what it would have set into the report, and you decide:

- TypeScript module and build settings, and the Vitest config, stay yours.
- ty and pytest settings (neither tool can extend a second config).
- uv's minimum safe versions for dependencies.
- Code formatting, and the Python stack's non-security pattern rules.
- golangci-lint (Go). It reads one config file and never combines two, so a project with its own `.golangci.yml` keeps it. cook lists the linters it leaves off (`gosec`, `noctx`, `bodyclose`...) and you add them by hand. The security floor and `go vet` still run.

When a config has a shape cook doesn't recognise, cook doesn't touch it. It prints the exact line to add by hand instead.

### Repos with several parts

Many repos mix things: a React `frontend/` next to a Go `backend/`, or a monorepo with `apps/*` and `packages/*`. One setup covers all of them, in one plan.

- **Finding the parts.** cook looks at the repo root, each top-level folder, and `apps/*`, `packages/*` and `services/*`. A folder is a part when it has its own project file (`package.json`, `go.mod`, `pyproject.toml`, `Cargo.toml`, `pubspec.yaml`, `Package.swift`, an Xcode project, or a Gradle build).
- **cook's own stacks where they fit.** A part that matches a pre-built stack is set up exactly as above, inside its own folder. The `web` stack is built for React, so a Vue, Svelte, Angular or other non-React part gets a custom stack instead.
- **A custom stack where none fits.** cook reads what the part already uses (Makefile or Taskfile targets, `package.json` scripts, Go, Rust and Python tool settings, linter configs) and turns it into checks. Nothing is invented and the agent never writes it by hand.
- **Proven before saved.** During the dry run cook runs each command it found once. A command that can't run (tool not installed, missing script, broken config) is dropped, and the plan says why. A command that runs and finds problems is kept, because it works. Tests are never run here.
- **Nothing found means nothing set up.** A part with no checking tools is skipped, and the plan says so.
- **Checks only.** A custom stack runs the project's own tools. It adds no cook rules, no security floor and no config files. The linter configs it relies on are protected from the agent.
- **This repo only.** A custom stack is stored in `.cook/stacks/` and belongs to the repo it was built in. Copied into another repo, it is refused. Clones and forks of the same repo are fine. So are CI checkouts that download only recent history.
- **Mobile parts.** Flutter, Dart, Swift (SwiftPM or Xcode) and React Native folders, and Android apps in Java, are found and set up as custom parts from the tools they already run (`dart analyze`, `dart format`, `swift build`, SwiftLint, swift-format, Gradle lint, a React Native app's own scripts). cook also offers its mobile kits as rows you can take: a Dart `analysis_options.yaml`, a SwiftLint config, a swift-format config, and an Apple release check script (off by default). cook never edits Xcode project files; it prints the setting to change. A React Native app is never given the web stack.
- **When cook later ships a stack for that language**, `status` tells you and shows the command to switch. cook never switches by itself.

After setup, each edit runs the checks of the part it belongs to, and the end-of-turn warning lists results per part.

### Shell scripts

cook can check your shell scripts after each edit, beside any setup or with none. Setup tells you when it finds scripts; nothing is turned on until you say yes.

```bash
python3 ~/.claude/skills/cook/scripts/cook_shell.py on           # show the plan; add --apply to turn it on
python3 ~/.claude/skills/cook/scripts/cook_shell.py check        # list every problem, old ones too
python3 ~/.claude/skills/cook/scripts/cook_shell.py off --apply  # turn it off
```

- It runs ShellCheck, plus four rules of cook's own: downloads run straight away, certificate checks turned off, `eval` on a variable, and guessable temporary file names.
- It checks formatting with shfmt only if your `.editorconfig` sets indentation for scripts.
- Only new problems stop the agent. Old ones are counted, not raised.
- It needs `shellcheck` and `ast-grep` installed, and `shfmt` if you want formatting. cook installs none of them.
- zsh and fish scripts are not checked, and cook says so. A script changed by a command, not by an edit, is not seen until you run `check`.

### The security floor

Every setup installs a small set of security rules under `.cook/<stack>/floor/`. Examples: no `eval`, no unsanitised HTML, no secrets in browser code, no unverified login tokens, no subprocess calls without a timeout. These run in both empty and layered projects. Your own lint config cannot switch them off, and the hooks stop the agent from editing them. You can turn one rule off yourself (see "Turning things off"); `status` keeps showing it.

### The hooks

- **Before an edit:** the agent is blocked from editing the tool configs and anything under `.cook/`. It is told to install packages with the package manager, or to ask you, instead.
- **After an edit:** the linter and the security rules run on the file that just changed. Problems go straight back to the agent so it can fix them.
- **When the agent finishes its turn:** the type checker, the linter and the security rules run on the whole project. This is a warning only. It never stops the turn, and it reports errors and warnings separately. Tests do not run here; ask for them when you want them.

Each hook is its own row in the setup table, so you can turn any of them off per part. Protection of cook's own files under `.cook/` always stays on.

Output is kept short (the first 10 problems) to save tokens. A teammate without cook installed sees no errors from these hooks.

### Check, update or remove

```bash
python3 ~/.claude/skills/cook/scripts/cook_stack.py status          # what is installed, what is off, and is it current
python3 ~/.claude/skills/cook/scripts/cook_stack.py status --differences  # every place your configs differ from cook's, most important first
python3 ~/.claude/skills/cook/scripts/cook_stack.py update --apply  # move to a newer stack version, re-check custom parts
python3 ~/.claude/skills/cook/scripts/cook_stack.py remove --apply  # undo everything setup did
```

Each one shows its plan first when run without `--apply`. `remove` puts back the original files and deletes only cook's own hooks. If you edited a file after setup, cook leaves it and tells you. When `remove` puts back a package lockfile, it prints the command that brings installed packages back in line (for example `npm ci`); it does not run it. It also clears Python's `__pycache__` folders inside folders cook created, but nowhere else.

`status` also tells you if the package install failed during setup.

`update` keeps your choices: pieces you turned off stay off. If a new part appeared since setup, `update` shows it as its own table and sets it up only on your yes. To change one choice later, run custom setup again: the menu opens with today's choices filled in.

If Heph already set the project up, cook changes nothing.

### Inside a stack

Each stack lives in `stacks/<name>/`. `stack.json` lists the files to copy, the packages, the commands, and what to protect. `stacks/SPEC.md` describes every field, and `python3 scripts/check_stacks.py` checks every stack against it.

- The configs enforce every rule a tool can check.
- The stack's `SKILL.md` holds only the rules a tool cannot check. `MIGRATION.md` shows where every old rule went (kept in the repo, not installed).
- `node stacks/web/test.mjs` proves the web configs: good code passes, and each file in `fixtures/bad/` fails with its expected rule. It checks a TypeScript project and a project with only JavaScript. `test.mjs` in `stacks/python/`, `stacks/go/`, `stacks/rust/` and `stacks/kotlin/` does the same for those stacks (the Go proof needs `go`, `golangci-lint` and `ast-grep` installed; the Rust proof needs `cargo`, Clippy, rustfmt, `ast-grep` and `cargo-deny`; the Kotlin proof needs Java, `gradle`, `ktlint`, `ast-grep` and, for its Android step, the Android SDK).

## How to update

**The tool itself.** Type `/cook --update`, or ask your agent to "update cook". It downloads the latest version, shows what's new and installs it. `/cook --update --check` tells you what would change without changing anything.

- Your usage log and cache stay. Files cook no longer ships are removed.
- If you edited cook's own files, the update replaces your edits.
- cook never updates by itself.

`/cook --update` arrived in v1.15.4. On an older version, run the installer once instead:

```bash
curl -fsSL https://raw.githubusercontent.com/ndisisnd/cook/main/install.sh | bash
```

**The checks in your projects.** Updating cook leaves them alone. See [Check, update or remove](#check-update-or-remove).

**What cook produced.** cook reuses a cached routing decision whenever the task surface (the files, extensions, and prose it saw) matches a prior run. Change the surface — different files, a different prompt — and it re-routes and re-caches. There's nothing to refresh by hand; a new surface always gets a fresh run.

## FAQ

**Does cook write any of my code?** No. cook only reads your repo and outputs a standards payload. Your coding agent does the writing — cook just tells it what "good" looks like for the task at hand.

**I ran `/cook --react` and the security rules I expected didn't load. Why?** Any explicit flag or prose argument skips the global P0 floor — the contract is "load exactly what I named." Run plain `/cook` to keep the floor, or add `--global` to opt back in.

**My task is full-stack — is there a `--full-stack` flag?** No. There are no layer modes. cook matches concerns and domains by keyword, so a task that touches both UI and server just matches shelves from both sides at once.

**Where do the standards come from, and are they current?** They're a bundled library under `standards/`, curated per language. Security is covered by `refs/security.md`, `refs/auth.md` and `refs/crypto.md` in the Global shelf, plus platform rules in the other shelves. All of it ships in the public install. Every standards file carries a `last_reviewed` date, and `scripts/check_freshness.py` warns when one passes 90 days. The flag namespace in this README is a snapshot — `vocab/tag-vocabulary.json` is the source of truth and may grow.

## License

[MIT](LICENSE.md)

## Acknowledgments

cook's standards are a compression of prior art, not original research. The libraries lean on:

- **[OWASP](https://owasp.org)** — the security rules are built on the OWASP Cheat Sheet Series, the [ASVS](https://owasp.org/www-project-application-security-verification-standard/), the [Top 10](https://owasp.org/www-project-top-ten/), and CWE mappings, spanning credentials, crypto, auth, input validation, XSS, API and transport security, supply chain, and more.
- **[Airbnb JavaScript Style Guide](https://github.com/airbnb/javascript)** — a reference point for the JavaScript, TypeScript, and React conventions.
- **Clean Code and Clean Architecture** (Robert C. Martin), and the **SOLID** and **DRY** principles they popularized — the backbone of the global engineering floor.
- **[WCAG](https://www.w3.org/WAI/standards-guidelines/wcag/)** — the accessibility rules across the CSS and framework shelves.
- **IETF specifications** — HTTP and REST semantics ([RFC 9110](https://www.rfc-editor.org/rfc/rfc9110.html)). cook uses its own error shape, not Problem Details ([RFC 9457](https://www.rfc-editor.org/rfc/rfc9457.html), which replaced RFC 7807).
- **Established patterns** the shelves codify — Dependency Injection / Inversion of Control, expand-contract database migrations, the DataLoader / N+1 pattern for GraphQL, and [Semantic Versioning](https://semver.org) for release discipline.
- The **community linters and formatters** whose defaults the shelves encode — ESLint, Prettier, Biome, Stylelint, SwiftLint, swift-format, `dart format`, Black, and Ruff.
- The **official language, framework, and platform docs** each domain shelf draws from — among them React, Next.js, Vue, Node.js, Flutter/Dart, Swift, Apple's Human Interface Guidelines, PostgreSQL, MySQL, SQLite, Electron, Tauri, Supabase, and GraphQL, plus the state and testing libraries they cover (Redux, Zustand, TanStack Query, Bloc, Riverpod; Jest, Vitest, Testing Library, MSW, Playwright, XCTest, and Swift Testing).

Trademarks and guidelines belong to their respective owners; cook restates and condenses their guidance for coding agents and claims no endorsement.

---

Dedicated to JC 💕