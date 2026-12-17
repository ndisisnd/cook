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
<img src="https://badgen.net/badge/domains/14/8B5CF6" alt="domains">
<img src="https://badgen.net/badge/concerns/7/orange" alt="concerns">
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

<!-- mkpub:release v1.7.0 -->
> [!NOTE]
> **🚀 New in v1.7.0 · Set up a project with one command, with checks that run while the agent works**
>
> Type `/cook --setup` or ask your agent to "set up this project with cook". cook shows you the plan, and on your yes adds the type checker, linter and a security floor, then runs them automatically in Claude Code: after every edit, and as a warning at the end of each turn. Existing projects keep their own settings, and one command undoes it all. Web stack 0.3.0, Python stack 0.2.0. Re-run the installer to pick it up.
> Update with `curl -fsSL https://raw.githubusercontent.com/ndisisnd/cook/main/install.sh | bash` · [Release notes](RELEASES.md)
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

**Shelf (1):** `--global` — loads `standards/global/SKILL.md` + all 7 concern refs (P0 + full concern set). Use when you want the global floor without auto-detection.

**Concerns (7):** `--security`, `--auth`, `--crypto`, `--api-design`, `--error-handling`, `--cicd`, `--ai` — each loads one ref from `standards/global/refs/`; no P0. Architecture, performance and debugging rules now live in the always-loaded `standards/global/SKILL.md`.

**Domains (14):** `--react`, `--nextjs`, `--css`, `--flutter`, `--dart`, `--swift`, `--apple`, `--ios`, `--macos`, `--typescript`, `--nodejs`, `--database`, `--supabase`, `--graphql` — loads the domain `SKILL.md` plus every ref with no file pattern in its `_INDEX.md` (always loads) and the refs whose file pattern matches the files the task touches (`--path`, else the git diff). With no file signals it loads the full shelf and the envelope says `fallback_reason: "no_file_signals"`. With prose, keyword matches are added. `--ios` and `--macos` also load the shared `--apple` shelf the same way (`--ios:all` adds the full `apple` shelf).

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
| `/cook --global` | `standards/global/SKILL.md` + all 7 concern refs; no auto-detection |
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
| Global | Universal rules loaded on every task, and the one home for cross-language security: untrusted input, injection, output encoding, secrets, logging, access control, error handling and change quality. Concern refs add depth for API design, error handling, security (XSS, CSP, SSRF, uploads, supply chain), auth, cryptography (AEAD, key rotation, TLS), CI/CD, and AI features (prompts, tool calls, agents, RAG, MCP servers). Reviewed against OWASP, NIST and IETF guidance; targets OWASP Top 10 2025 and NIST SP 800-63B-4 |
| CSS | Deliberately lightweight, principle-driven presentation-layer standards — CSS is styles, not correctness-critical, so the SKILL favours judgment and consistency over rigid rules: six battle-tested principles (keep specificity low, scope by default, tokenize, lay out with Flexbox/Grid, use the platform, compose over override) plus a minimal accessibility/security floor. Depth lives in on-demand refs: architecture (`@layer`, methodology, `@scope`), layout (Grid/subgrid/container queries/logical properties), theming (custom properties, `oklch()`/`light-dark()`), performance (compositor animation, `content-visibility`, fonts), accessibility, tooling (Stylelint/PostCSS/Sass), security, and Baseline Widely Available features, and a **TailwindCSS** sub-standard (v4 `@theme`, `cn()`/`tailwind-merge`, `cva`). Co-loads with the framework shelves |
| Dart | Dart 3.14 language correctness: null safety, sealed classes, records and patterns, class modifiers, async and naming, plus an `analysis_options.yaml` lint kit (`lints` 6.1, `flutter_lints` 6.0) and testing (mocktail, fake_async) |
| Database | PostgreSQL 15+ (19 current): transaction-mode pooler traps, RLS outside Supabase, hardening, SQL traps, safe expand-contract migrations (`lock_timeout`, `NOT VALID`, `CONCURRENTLY`), and Redis/Valkey caching and invalidation |
| Flutter | Flutter 3.50: widgets and lifecycle, security, error handling with a sealed `Result` type, state management (BLoC/Cubit/Riverpod), navigation (go_router, auto_route), networking (Dio), notifications, localization, CI/CD, and widget, bloc and golden tests. Uses the project's own design tokens and helpers rather than named house-style classes |
| GraphQL | Authorization on every resolver, nullability, DataLoader batching, operation limits, schema evolution, inputs and payloads, plus a tooling kit (graphql-eslint, graphql-inspector, codegen) |
| Apple | Rules shared by iOS, iPadOS and macOS apps (Xcode 27): SDK baseline, SwiftUI app structure and Observation state, Keychain, permissions and privacy manifests, sign-in and transport security, signing secrets, Liquid Glass, accessibility, localization and formatting, SwiftData/Core Data, plus release and CI signing checks. Loads with every iOS or macOS task |
| iOS | Native iOS/iPadOS app development: scene lifecycle and the iOS 27 SDK rules, navigation and sheets, iPad and foldable adaptivity, UI components, background work, push, Live Activities and widgets, tracking and accounts, App Store distribution, and UI testing. iOS-only; shared Apple rules live in Apple |
| macOS | Native macOS app development: Apple-silicon architectures, AppKit bridging, scenes, windows, menus and menu bar apps, App Sandbox and TCC, hardened runtime, Developer ID signing and notarization, Mac App Store and Sparkle distribution, XPC and login items. macOS-only; shared Apple rules live in Apple |
| Next.js | Next.js 16.5 App Router and Pages Router: Server/Client Components, data fetching, Cache Components and caching, `proxy.ts`, Server Actions, security, performance, and testing |
| Node.js | Node.js 26 LTS runtime safety: event loop, streams, backpressure, graceful shutdown, async error handling, native TypeScript execution, `--env-file`, permission model, `node:` imports, and logging |
| React | React 19.3 and React Compiler: component patterns, hooks (`useEffectEvent`), state management (Zustand/Redux/TanStack Query), performance, security (XSS/CSP), testing (RTL/MSW/Vitest), and tooling (Vite 8) |
| Supabase | Table grants and RLS policies, publishable vs secret key boundaries (legacy anon/service_role retire early 2027), Postgres and Edge Functions, Storage, Realtime, the CLI v3 migration workflow, and the checks that enforce them (`supabase db advisors`, `db lint`, database tests) |
| Swift | Swift 6.2+ language correctness: optionals, error handling, strict concurrency (actors, Sendable, @MainActor), value types, protocols/generics (some/any), ARC, naming, access control, plus testing (Swift Testing), a tooling kit (SwiftLint, swift-format, per-group warnings-as-errors), and C/Obj-C interop |
| TypeScript | TypeScript 7.x (6.x API kept for tools): type safety, narrowing, modules, parsing untrusted data (Zod 4), tsconfig and ESLint tooling, and Vitest setup |

## Set up a project

cook can set up a project's checking tools for you: the type checker, the linter, and a small set of security rules. After setup, your coding agent gets those checks automatically while it works. You do not have to remember to run them.

**How to start.** Type `/cook --setup`, or ask your agent to "set up this project with cook". You can name the stack or package manager up front: `/cook --setup --stack web --pm pnpm`. In a repo with several parts, choose per folder with `--part backend=custom` (or `=web`, `=python`, `=skip`). cook's skill tells the agent to offer setup when you ask, or when a new project has no cook setup yet. It never sets anything up unasked.

### What setup does

- **Picks the stack.** cook ships two stacks today. `web` is TypeScript 7, React 19.3, Vite 8, Vitest 5 and ESLint 10. `python` is uv, Ruff, ty, pytest and ast-grep, on Python 3.14 or later. cook detects which one fits from the project's files. If it can't tell, it asks.
- **Shows a plan first.** Every run is a dry run by default. It lists each file it would add or change, the lines it would append, the packages it would install, and the hooks it would add. Your agent shows you this plan. Nothing changes until you say yes.
- **Checks uv first (Python).** If uv is missing or older than the stack needs, setup stops before changing anything and tells you to run `uv self update`.
- **Adds the tool configs.** In an empty project, cook copies its ready-made configs. In a project that already has its own configs, cook layers on top instead (see below). For a new Python project, cook looks at the layout: one package under `src/` keeps packaging on (the project is built and installed), while loose scripts turn it off. The plan says which.
- **Installs the tools** with the package manager the project already uses (npm, pnpm, yarn or bun, read from the lockfile; uv for Python). If there is no lockfile, it asks. When cook installs ESLint, it also swaps the project's `typescript` package for a TypeScript 6 compatibility alias that ESLint needs; `tsc` still runs TypeScript 7. The plan lists this swap. Without ESLint there is no swap.
- **Adds missing `.gitignore` lines.** Lines already there are left alone.
- **Adds Claude Code hooks** to the project's `.claude/settings.json`, next to any hooks you already have.
- **Keeps a record** in `.cook/stack.lock.json`, plus a backup of every file it changed. That record is what makes undo possible.

### Projects that already have configs

cook never rewrites your configs. It puts its own settings in files it owns under `.cook/`, and adds one line to your config that pulls them in underneath. Your own rules sit on top and win.

- TypeScript: one `extends` entry in `tsconfig.json`.
- ESLint: one import plus one spread at the top of your flat config.
- Ruff: one `extend` line in `pyproject.toml`.

If you already use a different linter (Biome, oxlint, an old `.eslintrc`, flake8, pylint or black), cook does not add a second one. Type checking and the security rules still run.

Whatever linter you use, its config files are protected too, not just cook's. The plan lists them (for example `.oxlintrc.json`, `biome.json`, `.flake8`), and the agent is blocked from loosening them.

Setup also reports every place your project is looser than cook, so you can decide whether to tighten it.

**What can't be layered.** Some tools have no way to extend another config. For those, cook writes what it would have set into the report, and you decide:

- TypeScript module and build settings, and the Vitest config, stay yours.
- ty and pytest settings (neither tool can extend a second config).
- uv's minimum safe versions for dependencies.
- Code formatting, and the Python stack's non-security pattern rules.

When a config has a shape cook doesn't recognise, cook doesn't touch it. It prints the exact line to add by hand instead.

### Repos with several parts

Many repos mix things: a React `frontend/` next to a Go `backend/`, or a monorepo with `apps/*` and `packages/*`. One setup covers all of them, in one plan.

- **Finding the parts.** cook looks at the repo root, each top-level folder, and `apps/*`, `packages/*` and `services/*`. A folder is a part when it has its own project file (`package.json`, `go.mod`, `pyproject.toml`, `Cargo.toml`).
- **cook's own stacks where they fit.** A part that matches `web` or `python` is set up exactly as above, inside its own folder.
- **A custom stack where none fits.** cook reads what the part already uses (Makefile or Taskfile targets, `package.json` scripts, Go, Rust and Python tool settings, linter configs) and turns it into checks. Nothing is invented and the agent never writes it by hand.
- **Proven before saved.** During the dry run cook runs each command it found once. A command that can't run (tool not installed, missing script, broken config) is dropped, and the plan says why. A command that runs and finds problems is kept, because it works. Tests are never run here.
- **Nothing found means nothing set up.** A part with no checking tools is skipped, and the plan says so.
- **Checks only.** A custom stack runs the project's own tools. It adds no cook rules, no security floor and no config files. The linter configs it relies on are protected from the agent.
- **This repo only.** A custom stack is stored in `.cook/stacks/` and belongs to the repo it was built in. Copied into another repo, it is refused. Clones and forks of the same repo are fine. So are CI checkouts that download only recent history.
- **When cook later ships a stack for that language** (Go is planned for v1.9.0), `status` tells you and shows the command to switch. cook never switches by itself.

After setup, each edit runs the checks of the part it belongs to, and the end-of-turn warning lists results per part.

### The security floor

Every setup installs a small set of security rules under `.cook/<stack>/floor/`. Examples: no `eval`, no unsanitised HTML, no secrets in browser code, no unverified login tokens, no subprocess calls without a timeout. These run in both empty and layered projects. Your own lint config cannot switch them off, and the hooks stop the agent from editing them.

### The hooks

- **Before an edit:** the agent is blocked from editing the tool configs and anything under `.cook/`. It is told to install packages with the package manager, or to ask you, instead.
- **After an edit:** the linter and the security rules run on the file that just changed. Problems go straight back to the agent so it can fix them.
- **When the agent finishes its turn:** the type checker, the linter and the security rules run on the whole project. This is a warning only. It never stops the turn, and it reports errors and warnings separately. Tests do not run here; ask for them when you want them.

Output is kept short (the first 10 problems) to save tokens. A teammate without cook installed sees no errors from these hooks.

### Check, update or remove

```bash
python3 ~/.claude/skills/cook/scripts/cook_stack.py status          # what is installed, and is it current
python3 ~/.claude/skills/cook/scripts/cook_stack.py update --apply  # move to a newer stack version, re-check custom parts
python3 ~/.claude/skills/cook/scripts/cook_stack.py remove --apply  # undo everything setup did
```

Each one shows its plan first when run without `--apply`. `remove` puts back the original files and deletes only cook's own hooks. If you edited a file after setup, cook leaves it and tells you. When `remove` puts back a package lockfile, it prints the command that brings installed packages back in line (for example `npm ci`); it does not run it. It also clears Python's `__pycache__` folders inside folders cook created, but nowhere else.

`status` also tells you if the package install failed during setup.

If Heph already set the project up, cook changes nothing.

### Inside a stack

Each stack lives in `stacks/<name>/`. `stack.json` lists the files to copy, the packages, the commands, and what to protect. `stacks/SPEC.md` describes every field, and `python3 scripts/check_stacks.py` checks both stacks against it.

- The configs enforce every rule a tool can check.
- The stack's `SKILL.md` holds only the rules a tool cannot check. `MIGRATION.md` shows where every old rule went (kept in the repo, not installed).
- `node stacks/web/test.mjs` proves the web configs: good code passes, and each file in `fixtures/bad/` fails with its expected rule.

## How to update

**The tool itself.** Re-run the installer — it fetches the latest tarball and unpacks it over your existing install:

```bash
curl -fsSL https://raw.githubusercontent.com/ndisisnd/cook/main/install.sh | bash
```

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
- **IETF specifications** — HTTP and REST semantics, and [RFC 7807](https://datatracker.ietf.org/doc/html/rfc7807) (Problem Details) for the API error-shape guidance.
- **Established patterns** the shelves codify — Dependency Injection / Inversion of Control, expand-contract database migrations, the DataLoader / N+1 pattern for GraphQL, and [Semantic Versioning](https://semver.org) for release discipline.
- The **community linters and formatters** whose defaults the shelves encode — ESLint, Prettier, Biome, Stylelint, SwiftLint, swift-format, `dart format`, Black, and Ruff.
- The **official language, framework, and platform docs** each domain shelf draws from — among them React, Next.js, Node.js, Flutter/Dart, Swift, Apple's Human Interface Guidelines, PostgreSQL, Supabase, and GraphQL, plus the state and testing libraries they cover (Redux, Zustand, TanStack Query, Bloc, Riverpod; Jest, Vitest, Testing Library, MSW, Playwright, XCTest, and Swift Testing).

Trademarks and guidelines belong to their respective owners; cook restates and condenses their guidance for coding agents and claims no endorsement.

---

Dedicated to JC 💕