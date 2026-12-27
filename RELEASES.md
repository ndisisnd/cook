# Releases

What's new for you, release by release.

## v1.25.1 — 2026-12-27

> Does cook really make code better? There is now a tool to measure it. No results yet.

### ✨ New

- **An eval suite** for TypeScript, JavaScript and Python: 90 coding tasks that score code written without cook and with it.
- **Nine measures in four groups:** correct, safe, careful and clean. No AI takes part in the scoring, so the same code always gets the same score.
- **One answer:** PASS, WARNING or FAIL. "No clear difference" is a WARNING, not a PASS.

### ⚠️ Known limits

- The step that runs an agent comes in v1.25.2, so there are no results yet.
- It lives in the repository (`evals/`) and is not installed with `/cook`.

### ⬆️ Getting this version

- Nothing changes in your projects. `/cook --update` brings the new version number.

## v1.25.0 — 2026-12-27

> Building an Android app or a Kotlin server? `/cook --setup` can now set up the checks for you.

### ✨ New

- **A Kotlin and Android setup.** Security is checked after each edit. At the end of a turn, Android Lint checks an app and the Kotlin compiler checks a server.
- **Six security checks.** Four always run: shell commands built as text, database queries built from strings, certificate checks turned off, and weak encryption. Two more are added when your code uses a WebView or Ktor's CORS plugin.
- **Your build stays yours.** cook installs nothing and changes no build file. If your build already runs ktlint, ktfmt, Spotless or detekt, cook runs them too.
- **Formatting after each edit** with ktlint, in new projects or where your `.editorconfig` has ktlint settings.
- **Hidden problems are reported**, such as `@Suppress` without a reason or a build told to ignore failures.

### 🔧 Better

- Android Lint shows only its first problem. cook shows the rest too, up to its usual limit of 10.
- The Kotlin and Android rules were checked by compiling them, and the wrong lines are corrected.
- `update` now finds a Rust project's tools when you start it from another folder.

### ⚠️ Known limits

- You need Java 17 or later and `ast-grep`. `ktlint` is optional.
- Gradle runs the project's own build code, even in setup's preview. Don't use it on a project you don't trust.
- The first Gradle run can hit the two-minute limit. cook reports it as timed out, never as passed.
- A project with only Java code gets a custom setup.

### ⬆️ Getting this version

- Run `/cook --update`, then `/cook --setup` in your project.

## v1.24.0 — 2026-12-27

> Building in Rust? `/cook --setup` can now set up the checks for you.

### ✨ New

- **A Rust setup.** Formatting and security are checked after each edit. Clippy, Rust's standard checker, runs at the end of a turn.
- **Six security checks.** Three always run: shell commands built as text, database queries built from strings, and certificate checks turned off. Three more are added when your code uses JWT tokens, CORS or an HTTP client.
- **An agent can't loosen the checks.** It can still edit `Cargo.toml`, but not the lint levels. Newly silenced lints are reported.
- **Stricter lints for new projects.** A project over 1,000 lines, or with its own lint settings, keeps what it has.
- **A 7-day wait for brand-new packages.** Older Rust versions ignore it.

### 🔧 Better

- A Rust workspace is set up once, not once per crate.
- Setup never downloads Rust packages or another Rust version.

### ⚠️ Known limits

- You install Rust (1.85 or later, with Clippy and rustfmt) and `ast-grep` yourself. `cargo-deny` is optional.
- The checks run the project's own build code, even in setup's preview. Don't use it on a project you don't trust.
- On a large project, the first end-of-turn check can hit its two-minute limit. cook reports it as timed out, never as passed.

### ⬆️ Getting this version

- Run `/cook --update`, then `/cook --setup` in your Rust project.

## v1.23.0 — 2026-12-27

> Got shell scripts? cook can now check them after each edit, in any project.

### ✨ New

- **Shell script checks.** They work beside a web, Python, Go or custom setup, or with no setup at all. Turn them on with `cook_shell.py on --apply`. Setup tells you when it finds scripts.
- **What is checked:** common script bugs (ShellCheck), formatting (shfmt, only if your `.editorconfig` sets it), and four risky habits: running a download unchecked, turning off certificate checks, running a variable as code, and guessable temporary file names.
- **Old scripts stay workable.** Only new problems stop the agent. Older ones are counted.
- **Your settings win.** A check that your `.shellcheckrc` turns off stays off, and the agent cannot edit that file.

### ⚠️ Known limits

- You install `shellcheck` and `ast-grep` yourself, and `shfmt` if you want formatting. cook shows the command.
- zsh and fish scripts are not checked, and cook says so.
- Scripts over 4,000 lines get a lighter check.
- A script changed by a command, not by an edit, is not seen until you run `cook_shell.py check`.

### ⬆️ Getting this version

- Run `/cook --update`.

## v1.22.0 — 2026-12-27

> Using cook's Go setup? It catches more mistakes, with far fewer false alarms.

### ✨ New

- **Eight more mistakes caught.** Examples: overwriting a list by accident, returning the wrong error, and skipping clean-up when a program exits early.
- **Skipped files are named.** When Go leaves a file out of a check because of its name or build tag, cook says so.

### 🔧 Better

- **The time limit rule for web requests is quieter.** It skips test files and accepts more correct forms. On two large open-source projects it went from 604 reports to 7.

### ⚠️ Known limits

- On a very large project, the first end-of-turn check can hit its two-minute limit. cook reports it as timed out, never as passed.

### ⬆️ Getting this version

- Run `/cook --update`. In a Go project that is already set up, then run `cook_stack.py update` to get the new checks.

## v1.21.0 — 2026-12-27

> Building a native Android app? cook now has Android rules, beside the Kotlin ones.

### ✨ New

- **Android rules.** 29 rules on state that survives, stored data, background work, permissions and layout. Load them yourself with `--android`.
- **Four files that load when needed:** Jetpack Compose (`--android:compose`), security (`--android:security`), release builds (`--android:build`), and Play Store and target versions (`--android:platform-and-play`).
- **Current Android.** A table shows what replaced older forms.

### ⚠️ Known limits

- The rules were checked against the official documentation, not by compiling examples.
- Play Store dates change. They were checked on 27 December 2026.
- The rules have not yet been compared with and without in an agent trial.

### ⬆️ Getting this version

- Run `/cook --update`.

## v1.20.0 — 2026-12-27

> Writing Kotlin? cook now has Kotlin rules, for apps and for servers.

### ✨ New

- **Kotlin rules.** 29 rules on null and Java values, errors, untrusted data, secrets, silenced checks, types and build files. Load them yourself with `--kotlin`.
- **Three files that load when needed:** coroutines and Flow (`--kotlin:coroutines`), tests (`--kotlin:testing`), and Spring and Ktor servers (`--kotlin:backend`).
- **Current Kotlin, by version.** A table shows what replaced older forms.

### 🐛 Fixed

- Setup no longer says that cook has no Kotlin rules.
- A Gradle build file in a React Native project no longer loads the React rules.

### ⚠️ Known limits

- Android platform rules (screens, permissions, storage, Play Store) are not covered yet.
- The rules were checked against the official documentation, not by compiling examples.
- The rules have not yet been compared with and without in an agent trial.

### ⬆️ Getting this version

- Run `/cook --update`.

## v1.19.0 — 2026-12-27

> Writing Rust? cook now has Rust rules, and loads them beside the Tauri rules in a Tauri app.

### ✨ New

- **Rust rules.** 32 rules on failures, untrusted input, secrets, silenced checks, ownership, dependencies and tests. Load them yourself with `--rust`.
- **Three files that load when needed:** async and tokio (`--rust:async`), `unsafe` code and C interfaces (`--rust:unsafe-ffi`), and public library APIs (`--rust:library-api`).
- **Current Rust, by version.** A table shows what replaced older forms in Rust, rand, axum, reqwest and sqlx.

### 🐛 Fixed

- The Bash portability file now has its review date. Its absence failed the automated checks for v1.18.0, but not cook itself.

### ⚠️ Known limits

- The rules were checked against the official documentation, not by compiling examples.
- cook does not run Clippy or rustfmt for you as a ready-made stack yet.
- The rules have not yet been compared with and without in an agent trial.

### ⬆️ Getting this version

- Run `/cook --update`.

## v1.18.0 — 2026-12-27

> Writing shell scripts? cook now has rules for Bash and `sh`, and finds scripts even when they have no file extension.

### ✨ New

- **Shell script rules.** 26 rules on safe deletes, outside data, secrets, error handling, temporary files and locks. Load them yourself with `--bash`.
- **Mac and Linux differences.** A second file loads when a script needs it (`--bash:portability`).

### 🐛 Fixed

- A shell script inside a web project no longer loads the React, Next.js and TypeScript rules.
- A task that touches only `.golangci.yml` now loads the Go rules.
- "On macOS" in a shell script task no longer loads the Mac app rules, unless the task signs or ships an app.

### ⚠️ Known limits

- zsh scripts are not covered.
- cook does not run ShellCheck for you yet. The rules tell the agent to run it, and to say so when it is missing.
- The rules have not yet been compared with and without in an agent trial.

### ⬆️ Getting this version

- Run `/cook --update`.

## v1.17.0 — 2026-12-27

> Writing Go? cook now loads Go rules for every Go task, with no setup needed.

### ✨ New

- **Go rules for every Go task.** 20 rules on errors, deadlines, goroutines, shared data, files and tests. Load them yourself with `--go`.
- **Two files that load when needed:** web services and JSON (`--go:http`), and databases (`--go:sql`).
- **Current Go, by version.** A table shows what to write instead of outdated Go, and the version each form needs.

### 🔧 Changed

- **The go stack is now 0.2.0.** Setup also copies the two new files. Run `cook_stack.py update --apply` in a project that already uses it.

### ⚠️ Known limits

- A task that only names a file in its text, such as "review main.go", makes cook ask the agent which rules to load.
- The rules have not yet been compared with and without in an agent trial.

### ⬆️ Getting this version

- Run `/cook --update`.

## v1.16.1 — 2026-12-27

> Agents can no longer quietly hide code from cook's security checks with an ordinary edit.

### 🐛 Fixed

- **Hidden checks.** When an edit adds an `ast-grep-ignore` comment, cook tells the agent to remove it and fix the code. In Go it also reports a fake "Code generated" line, which makes the linter skip the whole file.
- **Kotlin and Java servers** are no longer set up as Android apps. They get a compile check instead of an Android task they don't have.
- **Go database check.** Queries built from constants in the same file pass. Risky queries built a few lines earlier are now caught.
- **Rust.** cook reads the right edition in projects made of several packages.
- **Apple release check** now fails if `codesign` itself fails.

### 🔧 Changed

- **New Go setups** ignore `#nosec`. Use `//nolint:gosec` with a reason. A project that already has its lint config keeps it.
- **GitHub workflows:** the CI rules now recommend `actionlint`.

### ⚠️ Known limits

- The hidden-check report covers the agent's file edits, not files changed by a terminal command. A Go build tag can still hide a file.
- The Gradle and Rust changes were tested on what cook detects and suggests, not by running Gradle or Cargo.

### ⬆️ Getting this version

- Run `/cook --update`.

## v1.16.0 — 2026-12-27

> Building or calling an API? cook now loads the right rules, and they cover what goes wrong in production.

### ✨ New

- **Safer APIs.** Rules for repeated requests (no double orders), two people editing the same record, rate limits, long-running work and live streams.
- **Webhooks and calls to other services.** Check who sent it, never lose or repeat an event, and retry only when it is safe. Load it yourself with `--integrations`.
- **A guide for TypeScript APIs:** Express, Fastify, Hono, NestJS and tRPC, and sharing types with your app. It loads when a file you touch imports one of them, or with `--nodejs:api`.

### 🐛 Fixed

- **Everyday API requests load the API rules.** "Add a webhook handler" or "Add a POST /orders handler" used to match nothing.
- **Node.js:** cook no longer recommends `hpp()` for duplicate URL parameters. It has no effect on them in Express 5.
- **NestJS:** cook's TypeScript rules no longer push changes that break NestJS or switch off its input checks.
- **Customer webhooks:** the "approved hosts only" rule now points to the safe way to call an address your customer chose.

### ⚠️ Known limits

- API tasks read more rule text than before. In a small trial on three easy tasks, code written with the old and the new rules passed the same checks.
- gRPC is not covered.

### ⬆️ Getting this version

- Run `/cook --update`.

## v1.15.4 — 2026-12-24

> Update cook with one command: `/cook --update`.

### ✨ New

- **`/cook --update`** downloads the latest cook, shows what's new and installs it. Asking your agent to "update cook" does the same. Your usage log and cache stay.
- **`/cook --update --check`** tells you what would change, and changes nothing.

### 🐛 Fixed

- **Old rule files are removed.** Updating used to leave behind rules that cook had dropped, and runs such as `/cook --database:all` still loaded them. Updating or reinstalling now clears them. Files you added yourself stay.

### ⬆️ Getting this version

- Older versions don't have the command yet, so run the install line once more: `curl -fsSL https://raw.githubusercontent.com/ndisisnd/cook/main/install.sh | bash`. After that, use `/cook --update`.

## v1.15.3 — 2026-12-24

> cook stops adding rules for tools your project doesn't use. Found by trying it on ten real open-source apps.

### 🐛 Fixed

- **Next.js rules** no longer load just because a folder is called `app` or `pages`. They load when your project uses Next.js, or when cook can't find a `package.json`.
- **Rust, Go and other non-web files** in a project that also has React no longer get React, TypeScript or Node.js rules.
- **Solid apps** no longer get React rules.
- **Desktop apps.** UI files get only their UI rules, even inside a folder called `tauri` or when they borrow a type from Electron. More Electron main-process files are recognised.
- Writing "Next.js" in a task now loads the Next.js rules. Before, only "nextjs" did.

### ⚠️ Known limit

- An Electron main-process file is missed if it neither imports `electron` nor sits in a `main`, `preload` or `electron` folder. Add `--electron` for those.

## v1.15.2 — 2026-12-23

> Nothing changes for you: GitHub now checks every change to cook.

### 🔧 Changed

- Every push and pull request runs cook's own tests. Changes to a stack also run the web, Python and Go stack proofs; before, only the web stack was checked.

## v1.15.1 — 2026-12-23

> Nothing changes for you: cook's own tests now live in the repo.

### 🔧 Changed

- cook's tests are now public, in `tests/`. Run them all with `python3 tests/run_all.py`. They are not installed with `/cook`.

## v1.15.0 — 2026-12-23

> cook now has rules for feature flags and event tracking, whichever vendor you use.

### ✨ New

- **Feature flags and experiments.** The main rule: a flag may hide a feature, but never decides who is allowed to use it. Also covers what happens when the flag provider is down, keeping people in the same group, and counting only those who saw a variant. Load them with `--feature-flags`.
- **Event tracking.** Consent before the analytics tool starts, on web and mobile, then personal data and accurate counts. cook gives no legal answers: it follows your project's decision, and tells you if there isn't one. Load them with `--event-tracking`.
- cook spots these tasks from your words, or from a flag or analytics tool used in a file you touched. A command-line flag does not trigger them.

### 🐛 Fixed

- The flag list and manual guide now give the right number of cross-cutting rule sets.

## v1.14.0 — 2026-12-23

> cook now has rules for Vue, Electron, Tauri and MySQL, and full rules for SQLite.

### ✨ New

- **Vue.** Rules for Vue 3 components, Pinia, Vue Router, type checking and tests, including the props mistake that silently stops updates. Vue 2 projects do not load them. Load them yourself with `--vue`.
- **Electron.** Rules for the main process, preload scripts, packaging and updates, with a table of old APIs and their replacements. Load them with `--electron`.
- **Tauri.** Rules for Tauri 2, starting with the one most apps miss: your own commands are open to every window until you list them. Load them with `--tauri`.
- **MySQL.** How to change a live table without blocking writes, fill a new column safely and retry after a deadlock, with notes for MariaDB and PlanetScale. Load them with `--database:mysql`.
- **SQLite.** Now also covers backups, connection settings, strict tables and what `ALTER TABLE` can do.

### 🔄 Changed

- When cook cannot tell which database a project uses, it loads only the rules that hold for any database and says so. Before, it assumed Postgres. To name the engine, say it in the task, put a connection URL in `.env.example`, or use `--database:postgresql`.
- cook looks at each file you touch, not only the project's main framework. React rules no longer load for an Electron main file, a Tauri Rust file or a Vue component.

### 🐛 Fixed

- Setup on a Vue project finds `vue-tsc`, and checks `.vue` files as you edit when the project's ESLint can read them.

## v1.13.0 — 2026-12-23

> cook now has rules for Python type checkers, Cypress, Sentry, Cloudflare and Kubernetes.

### ✨ New

- **Kubernetes.** Rules for manifests, Helm charts and Kustomize: safe container settings, secrets, health checks and changes that cause outages. cook recognises a manifest by its contents, so CI and Docker Compose files do not trigger it. Load them yourself with `--kubernetes`.
- **Cloudflare.** Rules for Workers, KV, D1, R2, Queues and Durable Objects, for both Wrangler and the newer `cf` tool. Load them with `--cloudflare`.
- **Sentry and error monitoring.** The main rule: a Sentry upgrade can start sending user data without any code change, so say exactly what may be collected. Load them with `--monitoring`.
- **Cypress.** Includes the new way to read secrets, because Cypress 16 removed the old one. Load them with `--typescript:cypress`.
- **mypy, pyright and basedpyright.** How to silence one error without hiding others, and settings that reach further than they look. Load them with `--python:typecheckers`.

### 🐛 Fixed

- Cypress tests no longer get Vitest and Jest advice.
- Cloudflare D1 projects get the SQLite rules instead of the Postgres ones.
- The Python rules now say to keep Poetry, Black, Flake8 or Pylint if the project uses them. Projects that ran setup get this on `cook_stack.py update` (python stack 0.4.0).

## v1.12.3 — 2026-12-23

> SQLite tasks now get a warning about migrations that silently delete data.

### ✨ New

- SQLite rules. They cover rebuilding a table without deleting related rows, a warning about Drizzle's generated migrations, and starting write transactions so they wait their turn instead of failing. Load them yourself with `--database:sqlite`.

### 🐛 Fixed

- cook's Python checks accept the correct way to silence one pyright error (`# pyright: ignore[rule]  # reason`) and `# pyright: strict`. Switching checks off for a whole file is still blocked.
- Setup finds mypy configured in `setup.cfg`, so it no longer adds a second type checker when mypy is installed.
- Projects that ran setup get the Python fixes on `cook_stack.py update` (python stack 0.3.2). If you edited your copy, it stays yours.

## v1.12.2 — 2026-12-23

> cook stops giving Postgres advice to MySQL and SQLite tasks, and React tools to Vue projects.

### 🐛 Fixed

- MySQL and SQLite tasks no longer load Postgres rules. cook reads the engine from your task, your SQL files, your Prisma or Drizzle config, or your database driver. If it can't tell, nothing changes. Rules written for MySQL and SQLite come in a later release; until then these tasks get cook's general rules.
- Setup no longer recommends the React-based `web` stack for Vue, Nuxt, Svelte, Angular, Solid, Preact or Astro projects that don't use React. It builds a custom stack from the tools you already run.

## v1.12.1 — 2026-12-21

> The Python rules now read true in every Python project, with or without stack setup.

### 🐛 Fixed

- Safety rules no longer go missing without setup. Rules that used to say only "the stack checks this" (FastAPI debug mode, open CORS with login cookies, unchecked JWT tokens, SQL built from strings, minimum safe library versions, forced tool choice, running untrusted data as code) are now plain "never do this" rules.
- No false safety net. Lines like "sockets are blocked" and "warnings fail the run" now say what to do instead: tests never touch the network, a warning is a bug.
- Instructions fit your project. Dependency, script, settings and test-plugin rules say when they apply (for example "in uv projects"), so a pip or Poetry project isn't told to use uv.
- Projects that ran setup get the new wording on `cook_stack.py update` (python stack 0.3.1). If you edited your copy, it stays yours.

## v1.12.0 — 2026-12-21

> Python tasks now get cook's Python rules in every project, with or without stack setup.

### ✨ New

- Python rules everywhere. Touch a `.py` file, or name a Python library such as FastAPI, Polars or pandas, and cook loads the Python rules. It adds the FastAPI, data or Anthropic SDK guide when your code uses that library. Before this, Python rules only reached projects that had run `/cook --setup`.
- One copy of the rules. cook reads them straight from its Python stack, so the stack and the routed rules can never disagree.
- No double loading. A project that ran setup already has the rules in `.claude/skills/cook-python/`. cook uses that copy and leaves its own out, whatever version the copy is.
- New flags: `--python`, `--python:all`, `--python:api`, `--python:data`, `--python:ai`.
- Nothing changes for other languages. A web file in a repo that also holds Python still gets only web rules.

## v1.11.0 — 2026-12-20

> Go projects now get a pre-built cook stack, and setup adds security rules based on what your code actually uses.

### ✨ New

- A Go stack. `go vet`, golangci-lint with its security and HTTP checkers switched on, `go test`, govulncheck, and a security floor that catches SQL built from strings, `sh -c` commands, switched-off certificate checks and missing timeouts. It installs nothing: setup checks that `go`, `golangci-lint` and `ast-grep` are installed and new enough, and stops with an install hint if not.
- Your golangci-lint config stays yours. golangci-lint can't combine two configs, so a project with its own keeps it, and cook lists the checkers it leaves off as rows you can act on.
- Security rules built from your code. Setup scans the code once. When it finds a risk area only some projects have (HTML templates, JWT tokens, CORS, GORM), it adds the matching rule as a security row, with the line that triggered it. You can turn it off like any security rule. The Go stack has four today.

## v1.10.0 — 2026-12-20

> Rule fixes for the non-web languages are complete.

### 🐛 Fixed

- Swift rules no longer let the agent add new CocoaPods dependencies. CocoaPods stopped accepting new or updated pods on 2 December 2026, so a new pod can never get a security fix.

## v1.9.1 — 2026-12-18

> A small clean-up after v1.9.0. Two fixes you might notice, nothing new to learn.

### 🐛 Fixed

- Turning off "guard your own lint configs" now really lets the agent edit your own configs, such as `tsconfig.json`. Before, a wider stack pattern kept guarding them. Configs cook created stay guarded.
- cook's routing cache no longer loses entries when two cook runs write to it at the same time. In a test of 40 writes at once, the old version kept 17; this one keeps all 40.

## v1.9.0 — 2026-12-18

> Setup is now a conversation you steer. cook reads your project first, recommends a stack for each part, and shows one table with a row for every piece. You take all of it, some of it, or none of it. Your own settings stay unless you say otherwise, and cook only asks when a difference is worth your call.

### ✨ New

- The setup table. One row per piece (type check, lint, format, tests, each security rule, packages, `.gitignore`, each hook, agent rules), with what cook recommends, what you have today, the issues it would find in today's code, and a choice: `ADD`, `KEEP`, `ASK`, `OFF` or `SKIP`. Every row says why.
- Two setup modes. Recommended (the default) fills every row, and you answer only the few `ASK` rows. Custom (`/cook --setup --custom`) walks you through a menu, a few questions at a time. Nothing is pre-ticked, cook's pick is marked, and "use the recommendation for the rest" is always on offer.
- Partial setups. Keep your own linter and add cook's type check and security rules (hybrid). Use a tool cook doesn't know by typing its command ("Other"), with an optional per-file form so it runs after each edit.
- Turn anything off with `--off lint` (every part) or `--off api:hook.stop` (one part). It stays off across updates, and `status` lists it. You can turn a security rule off too, but only by naming it yourself.
- cook reads your project before planning: your Claude Code hooks, formatter, commit hooks, CI workflows, and the tool preferences your agent finds in `CLAUDE.md` / `AGENTS.md`.
- Existing issues. The dry run counts what each check it can already run would flag in today's code (cook's own checks are counted right after install), and points out the rules that flag the most so you can decide.
- Mobile parts. Flutter, Dart, Swift (SwiftPM and Xcode), Android and React Native folders are found and set up from the tools they already run. cook's Dart, SwiftLint and swift-format kits and the Apple release check are offered as rows.
- `status --differences` lists every place your configs differ from cook's, most important first. `--use-cook <key>` switches one to cook's value, and `remove` puts yours back.
- Choices files (`--choices`). Write your choices as JSON by hand and run setup without an agent, including in CI.
- `update` shows parts added since setup as their own table, and sets them up only on your yes.

### 📈 Improved

- The stacks are now web 0.4.0 and python 0.3.0. Their content is the same, but every file, package and command is tagged with the piece it belongs to.
- In mixed setups, your own commands get the same output clean-up as custom stacks.
- An end-of-turn format check (report only, never fixes) when the part has a formatter.
- Two flaky tests are fixed: the routing-arguments check that broke when runs overlapped, and the Python stack test's shared temp folder.

### Behaviour change

- Two things that used to happen silently now ask first: the TypeScript 6 alias swap for ESLint (when you already have `typescript`), and adding a cook hook next to one of yours that does the same job. Guarding your own lint configs from the agent is now its own row, on by default, that you can turn off.
- The record file is now `lockVersion` 2. It adds per-part fields: `setupMode`, `start`, `pieces`, `off`, `origin`, `guardFiles`, `issues` and `overrides`. Old records still work, and they are upgraded on the next setup or update. Heph reads it as before.

### Not in this release

- A shipped Go stack, and new security rules built from your code: v1.11.0.
- Named support for Biome, Prettier and Jest (today they come in through `package.json` scripts or "Other"): a v1.10.0 candidate.
- Flutter, Android (Gradle) and a full React Native install were tested with stand-in tools only. Dart, Swift, SwiftLint and swift-format were tested for real.

## v1.8.0 — 2026-12-17

> Setup now works on repos that mix languages or hold several projects, like a React front end with a Go back end. cook sets up its own stack where one fits, and for everything else it builds checks from the tools the project already uses, after running each one to make sure it works. One plan, one yes, and every edit is checked by the tools of the folder it belongs to.

### ✨ New

- Repos with several parts. cook finds them (root, top-level folders, `apps/*`, `packages/*`, `services/*`) and shows one plan for all of them.
- Custom stacks. For a part with no cook stack, cook reads its Makefile or Taskfile targets, `package.json` scripts and Go, Rust or Python tool settings, and turns them into checks. Nothing is invented: a part with no tools is skipped and the plan says so.
- Proven before saved. The dry run runs each command once. Commands that can't run are dropped with the reason; commands that run and find problems are kept. Tests are never run.
- `--part ROOT=STACK|custom|skip` lets you choose per folder, on `setup` and `update`.
- A custom stack belongs to its own repo. Copied elsewhere it is refused; clones, forks and CI checkouts of the same repo work.
- When cook ships a stack for a custom part's language (Go in v1.9.0), `status` says so and shows how to switch. It never switches by itself.

### 📈 Improved

- Readable Go and Rust problems in the hooks: `go build`, `go vet`, gofmt, golangci-lint and cargo output.
- The hooks protect cook's files inside every part, not only at the repo root.

### Behaviour change

- None for single-project repos: setup, update and remove behave exactly as in v1.7.0.

### Not in this release

- `update` does not look for parts added after setup. Remove and set up again to pick them up.
- A Go stack with cook's own rules and security floor: planned for v1.9.0.

## v1.7.0 — 2026-12-17

> Type `/cook --setup` (or ask your agent to "set up this project with cook"), and cook installs the project's type checker, linter and a small set of security rules, then wires them into Claude Code so they run while the agent works. It shows you the plan first and changes nothing until you say yes. One command undoes it all.

### ✨ New

- Project setup. cook detects whether a project is web (TypeScript, React, Vite) or Python, shows a dry-run plan, and on your yes adds the configs, installs the tools with the package manager you already use, and records everything it did.
- Works with projects that already have configs. cook adds one line to your config that pulls its settings in underneath; your rules still win. It reports where your project is looser than cook, and it won't add a second linter if you already use another one.
- A security floor in every setup: a handful of rules (no `eval`, no unsanitised HTML, no unverified tokens, and more) that your lint config cannot switch off.
- Claude Code hooks. Each edited file is linted straight away and problems go back to the agent. At the end of each turn, the type checker and linter run as a warning only; the turn is never blocked. The agent cannot edit the tool configs or cook's files.
- A `/cook --setup` flag. It runs the same dry-run plan, and takes `--stack` and `--pm` if you want to choose up front.
- `status`, `update` and `remove`. `remove` restores the original files and removes only cook's hooks.
- A written spec for stacks (`stacks/SPEC.md` and a schema), so Heph and other tools read the same contract.

### 📈 Improved

- The installer now ships the stacks, so any agent with cook installed can find and apply them.
- Web stack 0.3.0 and Python stack 0.2.0. Python setup works for plain script folders as well as packaged apps, and runs every lint tool instead of stopping at the first failure.
- Your own linter settings are protected too, whichever linter you use, so the agent can't quietly switch a check off.

### Behaviour change

- cook's skill now offers setup when you ask, or when a new project has no cook setup. It never sets up unasked.
- If Heph already set a project up, cook leaves it alone.

### Not in this release

- Projects made of parts (for example a React front end with a Go back end) and stacks built from your own codebase: planned for v1.8.0.
- A Go stack: planned for v1.9.0.

## v1.6.0 — 2026-12-17

> cook is about half the size and just as sharp. Your agent reads about 40% less per task (6,100 tokens on average, from 10,200), and the blind test still catches all 36 planted bugs. Rules a tool can check now live in tools: lint and build checks enforce about 70 rules that used to be text. cook now targets Claude Code only.

### ✨ New

- A shared Apple library. Rules that apply to both iOS and macOS (Keychain, permissions, privacy manifest, signing, lifecycle, accessibility) now live once and load with either platform.
- Tool kits for seven libraries: Node.js, TypeScript, Next.js, GraphQL, CSS, Swift/Apple and database migrations. Each is copy-ready config plus samples that prove every check fires. A Dart/Flutter kit is included but not yet proven.
- Web stack 0.2.0: 19 more checks enforced by tools (accessibility, Testing Library and Vitest habits, decorators, how lint warnings may be silenced). Curated `export *` index files are allowed.
- Python stack 0.1.0: Ruff, ty, ast-grep and pytest catch all 55 planted mistakes in its samples, and install guards refuse unsafe library versions. Heph needs a small update before it can use it.
- Rules for apps that call AI models, loaded only when the task mentions them.

### 📈 Improved

- Every rule library was rewritten to one format: tools first, then Critical rules, then Major ones. Minor rules were removed and archived in `archive/v1.6.0/` (not installed).
- The rule library shrank from about 150,700 tokens to about 66,000. On the 10 routing test cases, what your agent receives fell 40%.
- About 20 wrong or outdated facts were fixed, including two that taught bugs: a secret key in Flutter build settings, and a token refresh that freezes the app. Next.js moves to the 16.5 patch floor, Node.js to 26, TypeScript to 7.
- The shared rules that load on every task now carry the security rules agents most often break: log injection, output encoding, SSRF and open redirects, safe randomness and certificate checks.
- Quality held: every rewritten library matched or beat the old rules on its own blind test, and a follow-the-rules experiment held its break rate (3 to 4 of about 140 checks) with 36% fewer tokens per task.

### Behaviour change

- `--ios` and `--macos` now also load the shared Apple rules. Pass `--apple` yourself to choose its scope.
- `--architecture`, `--performance` and `--debug` are gone; their rules are in the always-loaded shared file. `--ai` is new.
- A saved rule set is rebuilt when the task names something it lacks, so a task that says "React" no longer reuses a TypeScript-only set.
- cook no longer installs for Codex. Existing copies under `~/.agents/skills/cook` or in `~/.codex/config.toml` are left alone; remove them by hand if you like.

### Not in this release

- Skipping React rules that the web stack already enforces (no reliable way yet to detect the stack).
- Proof for the Dart/Flutter kit (needs the Dart SDK on the test machine).

## v1.2.0 — 2026-10-24

> cook is now cheaper to run. Each task takes one script call instead of four to six, your agent reads about a third of the instructions it read before, and the standards it receives are 18% smaller. Quality held: the blind test that checks cook still catches every planted defect scored 36 of 36.

### ✨ New

- One script call per task. The script does scanning, matching, routing and compiling in a single step. Before, your agent made four to six calls. A repeat task returns the finished payload straight from cache.
- Subagents read slices of one payload. Pass the payload path, and each subagent reads only the sections it needs. On a three-slice test, the subagents read 35% of the full payload.
- Core rules in auto mode. A React review always sees the hooks, performance and security rules. A TypeScript review always sees the error-handling rules. In testing, a plain task summary used to miss these.
- `--explain` shows why each rule was loaded or left out.

### 📈 Improved

- The protocol your agent reads per call is about 3 KB, down from 6 to 10 KB.
- Bare domain flags are precise. `--react` now loads the domain core plus only the rules that match the files you touched. On the react-nextjs test, that is 55 KB instead of 80 KB, a 31% cut.
- Keywords are precise. 210 loose keywords were replaced or removed, so short everyday words such as "index" and "layout" no longer load a whole shelf. Test code inside a normal file still loads the testing rules.
- In auto mode, the payload is 18.4% smaller than v1.1.0, measured on the six test fixtures (257,354 bytes against 315,536).
- Quality check: the blind test scored 36 of 36 at release. Two misses were found and fixed on the way. Test code inside a normal file skipped the testing rules, and Phase 5b fixed this. One review missed a finding by its line number, and a fresh review scored 36 of 36.

### Behaviour change

- A bare `--<domain>` flag no longer loads the full shelf. If you want the old behaviour, pass `--<domain>:all`, for example `--react:all`.
- With no file signals, a bare flag still falls back to the full shelf.

### Not in this release

- Moved to v1.2.1: Node 26 LTS standards, shorter "why" prose in the rules, and more compact output.

## v1.1.0 — 2026-10-23

> cook now covers iPhone and iPad apps, and it ships a full set of security rules, including a new one for encryption. The standards were brought up to date with the tools and versions current in October 2026, and several are much shorter, so your agent reads less to get the same guidance. This release takes cook to thirteen technology areas and nine cross-cutting concerns.

### ✨ New

- Standards for iPhone and iPad apps: app lifecycle, navigation, accessibility, background work, privacy, account deletion and App Store signing. SwiftUI work no longer pulls in Mac-only rules, and Mac work no longer pulls in iPhone rules.
- A new cryptography concern covers encryption choices, random numbers, key rotation and TLS. Ask for it directly, or let cook load it when your task mentions encryption.
- Security rules that used to live in a private library now ship with cook. They were checked against OWASP, NIST and IETF guidance, and 18 factual errors were fixed along the way.
- cook now flags standards that have not been reviewed recently, so stale rules show up before they mislead your agent.

### 📈 Improved

- Standards are refreshed to October 2026 versions: TypeScript 6, Node 24 LTS, Swift 6.2, macOS 26 with Xcode 27, PostgreSQL 16 to 18, Tailwind v4, OWASP Top 10 2025, React 19.3 and Next.js 16.4.
- Payloads are smaller. Measured on the rules your agent reads: React is 41% smaller, Next.js 32%, Swift 25% and TypeScript 19%. The whole library is 2% smaller even with the new iOS and security rules added, and 8% smaller without them.
- Rules that repeated each other across shelves now live in one place, so your agent no longer reads the same advice twice.

### 🐛 Fixed

- Flutter and React Native projects now load iOS rules for their iOS files, where before they loaded macOS rules.
- Rules that contradicted each other or recommended out-of-date settings were corrected, including unsafe database migration steps and end-of-life Node versions.

### Not in this release

- GraphQL, Supabase, Flutter and Dart have not been refreshed yet. They are planned for next releases.

## v1.0.0 — 2026-08-11

> cook gives your coding agent the right standards at the right moment. You describe the task; cook works out which languages, frameworks and concerns it touches, and hands your agent only the rules that apply — instead of a wall of guidance it has to wade through. This first release covers twelve technology areas plus a global set of rules that applies to any codebase, and works in both Claude Code and the OpenAI Codex CLI from a single install.

### ✨ New

- Ask your agent to run cook before any coding task and it loads the standards that match what you're actually changing — no manual setup, no choosing rules yourself.
- Standards for twelve areas: React, Next.js, TypeScript, Node.js, Swift, macOS, Flutter, Dart, CSS, GraphQL, SQL databases and Supabase — plus a global set of cross-cutting rules covering architecture, API design, security, authentication, error handling, performance, debugging and CI.
- Name what you want directly when you already know: ask for a specific area, or narrow to a single topic within it, and cook loads exactly that and nothing more.
- Describe a task in plain words instead of flags, and cook picks the relevant rules for you.
- Install in one line, with nothing to clone or configure. You can also install from a local copy when you're offline.
- Use the same install with the OpenAI Codex CLI as well as Claude Code. One copy on your machine serves both, so there's nothing to keep in sync and no second setup to maintain.
- Turn on a private, local record of which standards fire most often, so you can see what your work actually leans on. It's off by default and never leaves your machine.

### 📈 Improved

- cook remembers what it worked out for a project, so repeat runs on unchanged work return instantly instead of re-deriving everything.
- The compiled standards are written to a file rather than passed through your agent's context, which keeps long sessions from filling up with rules your agent has already read.
- Ask for a topic within an area and you get that topic, not the whole area — noticeably less to read for narrowly scoped work.
- Task descriptions are matched more precisely, so a passing mention of a common word no longer pulls in a whole set of unrelated rules.
- When you check what cook has been loading, the most useful ranking now leads.

### 🐛 Fixed

- Installing no longer trips GitHub's rate limit partway through and leaves you with a half-installed copy.
- Installing survives brief delays in GitHub's content delivery, instead of failing when you reinstall right after a push.
- Files you've changed but not yet staged are now recognised correctly, so cook routes to the right standards for work in progress.

### 🔒 Security

- cook only ever reads standards from inside its own installation. A rule pointing somewhere outside it is skipped and reported rather than quietly loaded.
