# Changelog

All notable changes to this project are documented here, newest first.

---

## 2026-12-27

### [88] — cook v1.25.1: the eval suite (release)

cook v1.25.1 is ready: it can now be measured whether code written with cook is better than code written without it. Nothing changes in how cook works in a project.

Spec: plan-quality-proof, v1.25.1 (workspace/update/plan-quality-proof.md)

- `scripts/cook_stack.py`: Changed — `COOK_VERSION` 1.25.1
- `RELEASES.md`: Added — v1.25.1 notes
- Tag: v1.25.1

### [87] — An eval suite for TypeScript, JavaScript and Python

90 coding tasks now score finished code before and after cook, without a model, and answer PASS, WARNING or FAIL. This is the measuring tool only: no agent has been run with it yet.

Spec: plan-quality-proof, v1.25.1 (workspace/update/plan-quality-proof.md)

- `evals/suites/`: Added — 30 tasks per language in five evals, each with hidden tests, a good and a weak solution
- `evals/rubric.json`, `evals/scoring.py`, `evals/craft.py`: Added — nine measures in four groups, 100 points
- `evals/stats.py`: Added — paired permutation test, 95% range and the verdict
- `evals/run.py`: Added — `check`, `prepare`, `score`, `compare`, `power`
- `evals/README.md`, `evals/AUTHORING.md`: Added — how it works, and how to write a task
- `tests/test_evals.py`, `tests/run_all.py`: Added — tests for the scoring and the verdict
- `.github/workflows/evals.yml`: Added — proves all tasks when `evals/` changes
- `ARCHITECTURE.md`, `.gitignore`: Changed — mention the suite, ignore its installed packages
- Follow-up: v1.25.2 adds the step that runs the agent

### [86] — Fix a Kotlin test that failed on GitHub

The test for a missing Gradle now also passes on computers that have Gradle installed. cook itself is unchanged.

Spec: plan-language-tools, step 4 (workspace/update/plan-language-tools.md)

- `tests/test_cook_stack.py`: Fixed — `test_blockers` no longer sees the machine's own Gradle

### [85] — cook v1.25.0: Kotlin and Android setup (release)

cook v1.25.0 is ready: an Android app or a Kotlin server can now be set up with checks and security rules.

Spec: plan-language-tools, step 4 (workspace/update/plan-language-tools.md)

- `scripts/cook_stack.py`: Changed — `COOK_VERSION` 1.25.0
- `RELEASES.md`: Added — v1.25.0 notes
- Tag: v1.25.0

### [84] — Kotlin and Android setup

cook can now set up an Android app or a Kotlin server. It checks security and formatting after each edit, and runs the compiler or Android Lint at the end of a turn. It adds nothing to the project's build.

Spec: plan-language-tools, step 4 (workspace/update/plan-language-tools.md)

- `stacks/kotlin/`: Added — version 0.1.0; ktlint settings, six security rules, examples and a proof
- `stacks/stack.schema.json`, `stacks/SPEC.md`: Changed — the `kotlin` language and how its setup differs
- `scripts/cook_stack.py`: Changed — checks Java, Gradle, ast-grep and ktlint; leaves out tasks the build does not have
- `scripts/cook_stack.py`: Fixed — `update` checks Rust and Kotlin tools in the project's folder, not the folder it was started from
- `scripts/cook_layer.py`: Changed — picks the commands from what the project's build already runs
- `scripts/cook_hook.py`: Changed — one Gradle run per project, the full Android Lint report, newly silenced checks; a run that checked nothing counts as skipped
- `scripts/cook_detect.py`: Changed — tells Kotlin from Java-only projects, uses `detektMain`, names a missing library, plugin, Java version or Android SDK
- `scripts/cook_pieces.py`: Changed — Kotlin rows in the setup table
- `standards/kotlin/`, `standards/android/`: Fixed — lines that a compile check showed to be wrong or too absolute
- `tests/`, `.github/workflows/stacks.yml`: Changed — Kotlin tests and a proof on GitHub
- `README.md`, `ARCHITECTURE.md`, `FLAG-LIST.md`, `refs/protocol-setup.md`, `install.sh`: Changed — the Kotlin setup

### [83] — cook v1.24.0: Rust setup (release)

cook v1.24.0 is ready: a Rust project can now be set up with checks and security rules.

Spec: plan-language-tools, step 3 (workspace/update/plan-language-tools.md)

- `scripts/cook_stack.py`: Changed — `COOK_VERSION` 1.24.0
- `RELEASES.md`: Added — v1.24.0 notes
- Tag: v1.24.0

### [82] — Rust setup

cook can now set up a Rust project. It checks formatting and security after each edit, runs Clippy at the end of a turn, and stops an agent from loosening or silencing the checks. New projects get stricter lints. Larger ones keep their own.

Spec: plan-language-tools, step 3 (workspace/update/plan-language-tools.md)

- `stacks/rust/`: Added — version 0.1.0; Clippy lints, cargo-deny settings, a 7-day wait for new releases, six security rules, examples and a proof
- `stacks/stack.schema.json`, `stacks/SPEC.md`: Changed — the `rust` language and how its setup differs
- `scripts/cook_stack.py`: Changed — checks Rust tools in the project folder without downloading a toolchain; updates keep cook's lints
- `scripts/cook_layer.py`: Changed — adds the lint tables to `Cargo.toml`, workspaces included, and can remove them
- `scripts/cook_hook.py`: Changed — guards lint levels in `Cargo.toml`, reports newly silenced lints, names a missing Rust tool
- `scripts/cook_detect.py`: Fixed — one-file format check no longer reports child modules; a workspace's crates are no longer separate parts; check runs never download crates or toolchains
- `scripts/cook_pieces.py`: Changed — Rust rows in the setup table
- `standards/rust/SKILL.md`: Fixed — serde calls `deny_unknown_fields` with `flatten` unsupported, not broken
- `tests/`, `.github/workflows/stacks.yml`: Changed — Rust tests and a proof on GitHub
- `README.md`, `ARCHITECTURE.md`, `FLAG-LIST.md`, `refs/protocol-setup.md`, `install.sh`: Changed — the Rust setup, and a warning that its checks run the project's build code

### [81] — cook v1.23.0: shell script checks (release)

cook v1.23.0 is ready: shell scripts can be checked after each edit, in any project.

Spec: plan-language-tools, step 2 (workspace/update/plan-language-tools.md)

- `scripts/cook_stack.py`: Changed — `COOK_VERSION` 1.23.0
- `RELEASES.md`: Added — v1.23.0 notes
- Tag: v1.23.0

### [80] — Shell script checks

cook can now check shell scripts after each edit, beside any setup or with none. It finds scripts with no extension, stops only for new problems, and says what it could not check. Setup offers it when a project has scripts.

Spec: plan-language-tools, step 2 (workspace/update/plan-language-tools.md)

- `scripts/cook_shell.py`: Added — `on`, `off`, `status` and `check`; ShellCheck, shfmt and cook's own rules per edited script
- `kits/shell/rules/`, `kits/shell/rule-tests/`: Added — downloads piped to a shell, TLS checks off, `eval` on a variable, predictable temporary files
- `scripts/cook_hook.py`: Changed — edited scripts go to the add-on; `.shellcheckrc` is protected where it is on
- `scripts/cook_stack.py`: Changed — setup and status mention scripts; `update` keeps the add-on and `remove` takes it out
- `refs/protocol-setup.md`, `stacks/SPEC.md`, `README.md`, `ARCHITECTURE.md`: Changed — how the add-on works
- `scripts/gen_install_files.py`, `install.sh`: Changed — ship the add-on
- `tests/test_cook_shell.py`, `tests/run_all.py`, `.github/workflows/tests.yml`: Added — 22 tests; GitHub installs shfmt

### [79] — cook v1.22.0: Go tools (release)

cook v1.22.0 is ready: the Go setup catches eight more mistakes, with far fewer false alarms.

Spec: plan-language-tools, step 1 (workspace/update/plan-language-tools.md)

- `scripts/cook_stack.py`: Changed — `COOK_VERSION` 1.22.0
- `RELEASES.md`: Added — v1.22.0 notes
- Tag: v1.22.0

### [78] — Go setup: more checks, fewer false alarms

The Go setup now catches lists that overwrite each other, clean-up that never runs, a wrong nil error and old-style Go. cook's "no timeout" rule finds three forms it missed, and no longer reports test files. An edit to a file that the build leaves out is now reported instead of passing unread.

Spec: plan-language-tools, step 1 (workspace/update/plan-language-tools.md)

- `stacks/go/.golangci.yml`: Added — nilnesserr, fatcontext, containedctx, durationcheck, gocritic (two checks) and modernize
- `stacks/go/floor/rules/http-client-needs-timeout.yml`: Changed — finds `var c http.Client`, `new(http.Client)` and a renamed import; accepts a `Timeout` set on a later line and a transport with `ResponseHeaderTimeout`; skips tests
- `scripts/cook_hook.py`: Added — `go_skipped`, a note for files left out by a build tag or file name
- `stacks/go/SKILL.md`: Changed — rule 7 says how to limit a streaming client
- `stacks/go/stack.json`: Changed — 0.3.0
- `stacks/go/fixtures/bad/`, `stacks/go/floor/rule-tests/`, `tests/test_cook_hook.py`, `tests/test_check_stacks.py`: Added — eight bad examples and the new cases
- `stacks/SPEC.md`: Changed — skipped Go files

### [77] — cook v1.21.0: Android rules (release)

cook v1.21.0 is ready: native Android apps get their own rules, beside the Kotlin ones.

Spec: mega-plan-languages, Android (workspace/update/mega-plan-languages.md)

- `scripts/cook_stack.py`: Changed — `COOK_VERSION` 1.21.0
- `RELEASES.md`: Added — v1.21.0 notes
- Tag: v1.21.0

### [76] — Android rules

Native Android apps now get their own rules: state that survives, stored data, background work, permissions and layout, with a table of current forms. They load beside the Kotlin rules. "On Android" in a web, Flutter or React Native project does not load them.

Spec: mega-plan-languages, Android (workspace/update/mega-plan-languages.md)

- `standards/android/SKILL.md`: Added — 29 rules, checked against the official documentation, not compiled
- `standards/android/refs/compose.md`, `security.md`, `build.md`, `platform-and-play.md`: Added — Jetpack Compose; manifest, WebView and secrets; Gradle, R8 and signing; Play Store dates and target versions
- `standards/android/_INDEX.md`, `vocab/tag-vocabulary.json`: Added — routing by file, import and phrase
- `scripts/cook_route.py`, `scripts/cook_cache.py`: Added — `is_android_file`; a new app with no files yet loads `android` and `kotlin`
- `README.md`, `ARCHITECTURE.md`, `FLAG-LIST.md`, `SKILL.md`, `install.sh`: Changed — `--android` and its refs, 25 domains
- `tests/test_cook_run.py`, `tests/budgets.json`, `tests/check-vocab-parity.py`: Added — `test_android_rules`

### [75] — cook v1.20.0: Kotlin rules (release)

cook v1.20.0 is ready: Kotlin files get their own rules, for apps and for servers.

Spec: mega-plan-languages, Kotlin (workspace/update/mega-plan-languages.md)

- `scripts/cook_stack.py`: Changed — `COOK_VERSION` 1.20.0
- `RELEASES.md`: Added — v1.20.0 notes
- Tag: v1.20.0

### [74] — Kotlin rules

Kotlin files now get their own rules: null and Java values, errors and cancellation, untrusted data, secrets, silenced checks, types and build files, with a table of current forms by version. Android platform rules come later, on their own.

Spec: mega-plan-languages, Kotlin (workspace/update/mega-plan-languages.md)

- `standards/kotlin/SKILL.md`: Added — 29 rules, checked against the official documentation, not compiled
- `standards/kotlin/refs/coroutines.md`, `testing.md`, `backend.md`: Added — coroutines and Flow, tests, Spring and Ktor
- `standards/kotlin/_INDEX.md`, `vocab/tag-vocabulary.json`: Added — routing by file, import and phrase
- `scripts/cook_route.py`, `scripts/cook_cache.py`: Changed — `.kt` files load the shelf, and Gradle files only when they name Kotlin; a `.gradle` file no longer loads the React rules in a React Native project
- `scripts/cook_pieces.py`: Fixed — setup said that cook has no Kotlin shelf; it has no Kotlin or Android stack
- `README.md`, `ARCHITECTURE.md`, `FLAG-LIST.md`, `SKILL.md`, `install.sh`: Changed — `--kotlin` and its refs, 24 domains
- `tests/test_cook_run.py`, `tests/budgets.json`, `tests/check-vocab-parity.py`: Added — `test_kotlin_rules`

### [73] — cook v1.19.0: Rust rules (release)

cook v1.19.0 is ready: Rust files get their own rules, beside the Tauri rules in a Tauri app.

Spec: mega-plan-languages, Rust (workspace/update/mega-plan-languages.md)

- `scripts/cook_stack.py`: Changed — `COOK_VERSION` 1.19.0
- `RELEASES.md`: Added — v1.19.0 notes
- Tag: v1.19.0

### [72] — Rust rules

Rust files now get their own rules: failures and panics, untrusted input, secrets, silenced checks, ownership, dependencies and tests, with a table of current forms by version. In a Tauri app they load beside the Tauri rules.

Spec: mega-plan-languages, Rust (workspace/update/mega-plan-languages.md)

- `standards/rust/SKILL.md`: Added — 32 rules, checked against the official documentation, not compiled
- `standards/rust/refs/async.md`, `unsafe-ffi.md`, `library-api.md`: Added — tokio and async, `unsafe` and C interfaces, public library APIs
- `standards/rust/_INDEX.md`, `vocab/tag-vocabulary.json`: Added — routing by file, code and phrase
- `scripts/cook_route.py`, `scripts/cook_cache.py`: Changed — `.rs` files and Rust's config files load the shelf; "rust-coloured" does not
- `standards/tauri/SKILL.md`, `standards/tauri/_INDEX.md`: Changed — point to the Rust shelf
- `README.md`, `ARCHITECTURE.md`, `FLAG-LIST.md`, `SKILL.md`, `install.sh`: Changed — `--rust` and its refs, 23 domains
- `standards/bash/refs/portability.md`: Fixed — it had no review date, which failed GitHub's checks for v1.18.0
- `tests/run_all.py`: Added — the review date check, so a local run catches this
- `tests/test_cook_run.py`, `tests/budgets.json`, `tests/check-vocab-parity.py`: Added — `test_rust_rules`; Rust files in the older layout tests now expect the shelf

### [71] — cook v1.18.0: shell script rules (release)

cook v1.18.0 is ready: Bash and `sh` scripts get their own rules, and three cases of wrong or missing rules are fixed.

Spec: mega-plan-languages, Bash (workspace/update/mega-plan-languages.md)

- `scripts/cook_stack.py`: Changed — `COOK_VERSION` 1.18.0
- `RELEASES.md`: Added — v1.18.0 notes
- Tag: v1.18.0

### [70] — Shell script rules, and rules found by file again

Shell scripts now get their own rules: safe deletes, outside data, secrets, checks that cannot pass by accident, and what differs between Mac and Linux. A script beside a web app no longer loads the web rules, and a task that touches only `.golangci.yml` now loads the Go rules.

Spec: mega-plan-languages, Bash (workspace/update/mega-plan-languages.md)

- `standards/bash/SKILL.md`, `standards/bash/refs/portability.md`, `standards/bash/_INDEX.md`: Added — 26 rules, and a ref for Mac, Linux and `sh` differences
- `scripts/cook_route.py`: Added — `is_shell_file` reads the first line of a file with no extension; zsh is left out
- `scripts/cook_route.py`: Fixed — a shell script in a web project loaded the React, Next.js and TypeScript rules
- `scripts/cook_cache.py`: Fixed — a touched file did not load a shelf whose tag has another name (`.golangci.yml` and Go)
- `scripts/cook_cache.py`: Changed — "on macOS" in a shell script task no longer loads the Mac app rules, unless it signs or ships an app
- `vocab/tag-vocabulary.json`: Added — `shell-script` tag, so "run this in bash" loads nothing
- `README.md`, `ARCHITECTURE.md`, `FLAG-LIST.md`, `SKILL.md`, `install.sh`: Changed — `--bash`, `--bash:portability`, 22 domains
- `tests/test_cook_run.py`, `tests/budgets.json`, `tests/check-vocab-parity.py`: Added — `test_bash_rules`, which also runs the delete guard in each shell

### [69] — cook v1.17.0: Go rules for every Go task (release)

cook v1.17.0 is ready: every Go task gets Go rules, with no setup needed.

Spec: mega-plan-languages, Go (workspace/update/mega-plan-languages.md)

- `scripts/cook_stack.py`: Changed — `COOK_VERSION` 1.17.0
- `RELEASES.md`: Added — v1.17.0 notes
- Tag: v1.17.0

### [68] — Go rules for every Go task

Any Go task now gets Go rules, without running setup first. The rules grew from 11 to 20, with separate files for web services and databases, and a table of outdated Go to replace.

Spec: mega-plan-languages, Go (workspace/update/mega-plan-languages.md)

- `stacks/go/SKILL.md`: Changed — true with or without setup; nil errors, shared slices, goroutine exits, file access, clean-up, current Go by version
- `stacks/go/refs/http.md`, `stacks/go/refs/sql.md`: Added — handlers, JSON, shutdown; transactions, pools, rows
- `stacks/go/_INDEX.md`: Added — routing by file, import and phrase
- `scripts/cook_route.py`, `scripts/cook_cache.py`: Changed — `go` is a stack shelf, chosen by the touched `.go`, `go.mod`, `go.work` or `.golangci.*` file
- `vocab/tag-vocabulary.json`: Added — `golang` tag, so "make it go faster" loads nothing
- `stacks/go/stack.json`, `stacks/go/.golangci.yml`: Changed — go stack 0.2.0, setup copies the two refs
- `README.md`, `ARCHITECTURE.md`, `FLAG-LIST.md`, `SKILL.md`, `install.sh`: Changed — `--go`, `--go:http`, `--go:sql`, 21 domains
- `tests/test_cook_run.py`, `tests/check-vocab-parity.py`, `tests/test_check_stacks.py`: Added — `test_go_rules`

### [67] — cook v1.16.1: hidden checks and language fixes (release)

cook v1.16.1 is ready: it reports edits that hide code from the checks, and fixes Gradle servers, the Go database check, Rust editions and the Apple release check.

Spec: mega-plan-languages, faults F1-F8 (workspace/update/mega-plan-languages.md)

- `scripts/cook_stack.py`: Changed — `COOK_VERSION` 1.16.1
- `RELEASES.md`: Added — v1.16.1 notes
- Tag: v1.16.1

### [66] — Fix hidden checks, Gradle servers and the Go SQL rule

cook now tells the agent off when an edit hides code from its security checks. Kotlin and Java servers stop being treated as Android apps, and the Go database check stops flagging safe code.

Spec: mega-plan-languages, faults F1-F8 (workspace/update/mega-plan-languages.md)

- `scripts/cook_hook.py`: Added — `hidden_checks` reports an edit that adds `ast-grep-ignore` or a fake `Code generated` line in Go
- `scripts/cook_detect.py`: Fixed — new `jvm` kind for Gradle projects that are not Android, with a compile check instead of `lint`; Rust edition read from the workspace, 2015 when missing
- `scripts/cook_pieces.py`, `scripts/cook_stack.py`, `stacks/SPEC.md`: Changed — know the `jvm` kind
- `stacks/go/floor/rules/sql-string-building.yml`: Fixed — constants and query values pass; a query built on an earlier line is caught
- `stacks/go/.golangci.yml`: Changed — `#nosec` has no effect; `stacks/go/stack.json`: go stack 0.1.1
- `kits/apple/verify-release.sh`, `standards/apple/refs/tooling.md`: Fixed — the entitlement check fails when codesign fails
- `standards/global/refs/cicd.md`: Added — actionlint with ShellCheck
- `tests/`, `kits/apple/check.py`, `stacks/go/fixtures/`: Added — a test for each code fix

### [65] — README announces v1.16.0

The front page announces the complete API rules and how to update.

Spec: v1.16.0-plan (workspace/update/v1.16.0-plan.md)

- `README.md`: Changed — release note v1.15.4 → v1.16.0, concerns badge 10 → 11

### [64] — cook v1.16.0: complete API rules (release)

cook v1.16.0 is ready: API tasks load the right rules, with new rules for webhooks, retries, rate limits and TypeScript API frameworks.

Spec: v1.16.0-plan (workspace/update/v1.16.0-plan.md)

- `scripts/cook_stack.py`: Changed — `COOK_VERSION` 1.16.0
- `RELEASES.md`: Added — v1.16.0 notes
- Tag: v1.16.0

### [63] — Complete API rules: retries, webhooks, rate limits and TypeScript frameworks

Everyday API requests now load the right rules. They cover what goes wrong in production: repeated requests, fake or lost webhooks, unsafe retries and missing rate limits. Express, Fastify, Hono, NestJS and tRPC get their own guide.

Spec: v1.16.0-plan (workspace/update/v1.16.0-plan.md)

- `standards/global/refs/integrations.md`: Added — receiving and sending webhooks, calling other services
- `standards/nodejs/refs/api.md`: Added — Express, Fastify, Hono, NestJS, tRPC, sharing types with clients
- `standards/global/refs/api-design.md`: Added — idempotency keys, lost updates, rate limits, 202, server-sent events; Changed — 400/422 and 409 rows
- `standards/nodejs/refs/runtime-safety.md`: Fixed — `hpp()` has no effect on the query string in Express 5; Added — Hono has no body limit
- `standards/global/SKILL.md`: Fixed — the exact-host rule points to `refs/security.md` for hosts customers choose
- `standards/typescript/SKILL.md`, `standards/nodejs/SKILL.md`: Changed — NestJS is exempt from the erasable-syntax rule and must not run through `tsx`
- `scripts/cook_route.py`: Added — `api_prose`, `api_concerns`, `imports_node_server`, `LONE_REFS`, and `integrations` in `SDK_CONCERNS`
- `scripts/cook_cache.py`: Changed — uses the new signals in `derive_domains`, `derive_concerns` and `do_classify`
- `vocab/tag-vocabulary.json`, `standards/global/_INDEX.md`, `standards/nodejs/_INDEX.md`: Added — `integrations` tag, API and Express phrases, the api ref row
- `SKILL.md`, `README.md`, `ARCHITECTURE.md`, `FLAG-LIST.md`, `llms.txt`, `refs/protocol-manual.md`, `install.sh`: Changed — `--integrations`, `--nodejs:api`, 11 concern refs; README no longer credits RFC 7807
- `tests/test_cook_run.py`, `tests/baseline-v160.json`: Added — `test_v1160_api_rules`; the Fastify fixture gains the api ref

## 2026-12-24

### [62] — Public docs match v1.15.4

The front page announces the update command, and the security policy now covers project setup, hooks and updates, which it did not mention before.

Spec: v1.15.4-plan (workspace/update/v1.15.4-plan.md)

- `README.md`: Changed — release note v1.9.0 → v1.15.4, domain badge 14 → 20; Removed — "Go is planned for v1.11.0" (shipped)
- `SECURITY.md`: Changed — supported versions no longer name v1.0.0; scope rewritten
- `llms.txt`: Changed — 10 concern refs; Added — link to `refs/protocol-setup.md`

### [61] — cook v1.15.4: update with one command (release)

cook v1.15.4 is ready: `/cook --update` brings cook up to date and clears out files it no longer ships.

Spec: v1.15.4-plan (workspace/update/v1.15.4-plan.md)

- `scripts/cook_stack.py`: Changed — `COOK_VERSION` 1.15.4
- `RELEASES.md`: Added — v1.15.4 notes
- `refs/protocol-cook.md`: Changed — shorter wording, inside the size limit
- Tag: `v1.15.4`

### [60] — Update cook with one command

People can now type `/cook --update` to get the latest cook, instead of finding the install line again. Updating or reinstalling also removes old rule files that cook no longer ships; until now they stayed behind and could still load.

Spec: v1.15.4-plan (workspace/update/v1.15.4-plan.md)

- `scripts/cook_update.py`: Added — download, compare version and files, show release notes, run the new `install.sh`; `--check`, `--from DIR`; refuses a git clone, never downgrades
- `install.sh`: Added — generated `RETIRED` list and `remove_retired`; Fixed — retired ref files no longer stay in an existing install
- `scripts/gen_install_files.py`: Changed — a path that leaves `FILES` moves to `RETIRED`
- `SKILL.md`, `refs/protocol-cook.md`: Changed — route `--update` and "update cook"; wording tightened to stay inside the size limit
- `tests/test_cook_update.py`, `tests/run_all.py`: Added — 11 tests
- `README.md`, `FLAG-LIST.md`, `ARCHITECTURE.md`: Changed — document the command

### [59] — Keep the Electron routing note inside its size limit

The note added in entry 57 made the Electron rules slightly larger than their limit, which failed the size check. The detail already sits in the code, so the note goes back to its earlier wording.

Spec: v1.15.3-plan (workspace/update/v1.15.3-plan.md)

- `standards/electron/_INDEX.md`: Changed — drop the two details added in entry 57
- `scripts/cook_route.py`: Changed — the comment on `is_electron_file` covers the `x.main.ts` rule

### [58] — cook v1.15.3: desktop rules proven on real apps (release)

cook v1.15.3 is ready: it no longer adds rules for tools a project does not use.

Spec: v1.15.3-plan (workspace/update/v1.15.3-plan.md)

- `scripts/cook_stack.py`: Changed — `COOK_VERSION` 1.15.3
- `RELEASES.md`: Added — v1.15.3 notes
- Tag: `v1.15.3`

### [57] — Wrong rules stay out of desktop apps, Rust files and projects without Next.js

A trial on ten real open-source projects showed that cook finds Electron and Tauri files well, but often added rules for tools the project does not use. A folder named `app` or `pages` was enough to load Next.js rules, and a Rust file in a React project got React rules. Both now stop, and writing "Next.js" in a task loads its rules.

Spec: v1.15.3-plan (workspace/update/v1.15.3-plan.md)

- `scripts/cook_route.py`: Added — `without_next`, `other_language`, `ELECTRON_TYPE_IMPORT_RE`
  - Fixed — Rust, Go and other non-web files rule out the React, Next.js, TypeScript and Node.js tags; a Solid package rules out React
  - Fixed — a UI file in a folder named `tauri` or `electron`, or one that imports only Electron's types, no longer loads the desktop rules
  - Added — `x.main.ts` counts as an Electron main file in a package that depends on `electron`
- `scripts/cook_cache.py`: Fixed — an `app/` or `pages/` path hints at Next.js only where a package uses it, or no `package.json` is known; a task that names Node.js, Electron or Tauri keeps that tag
- `vocab/tag-vocabulary.json`: Fixed — "Next.js" is an alias; only "nextjs" was
- `standards/electron/_INDEX.md`, `ARCHITECTURE.md`: Changed — describe the rules above
- `tests/test_cook_run.py`: Added — 20 cases that copy the layouts of real projects
- Known limit: an Electron main-process file that neither imports `electron` nor sits in a main, preload or electron folder is not recognised

## 2026-12-23

### [56] — cook v1.15.2: GitHub checks everything (release)

cook v1.15.2 is ready: every change is tested on GitHub, and each check was shown to catch a deliberate mistake.

Spec: v1.15.2-plan (workspace/update/v1.15.2-plan.md)

- `scripts/cook_stack.py`: Changed — `COOK_VERSION` 1.15.2
- `RELEASES.md`: Added — v1.15.2 notes
- Tag: `v1.15.2`

### [55] — GitHub now checks the Python and Go stacks and cook's own tests

A broken change is now flagged when it is pushed, not when someone remembers to run the checks. Before this, GitHub checked only the web stack.

Spec: v1.15.2-plan (workspace/update/v1.15.2-plan.md)

- `.github/workflows/stacks.yml`: Added — `python` and `go` jobs, with the tool versions the stacks are written against
  - Changed — read-only token, time limits, newer action versions
- `.github/workflows/tests.yml`: Added — `main` runs `tests/run_all.py`, the review-date check, and checks `install.sh` and its file list; `network` runs the tests that install packages, on its own
- `ARCHITECTURE.md`: Changed — say what GitHub runs

### [54] — cook v1.15.1: tests you can trust (release)

cook v1.15.1 is ready: the tests are saved with the code, and a failure now means something is broken.

Spec: v1.15.1-plan (workspace/update/v1.15.1-plan.md)

- `scripts/cook_stack.py`: Changed — `COOK_VERSION` 1.15.1
- `RELEASES.md`: Added — v1.15.1 notes
- Tag: `v1.15.1`

### [53] — cook's tests move into the repo, and stop failing for no reason

cook's tests used to live in a folder git ignores, so they were not saved with the code. They are now in `tests/`, with one command to run them all. Two tests that could fail when nothing was wrong are fixed.

Spec: v1.15.1-plan (workspace/update/v1.15.1-plan.md)

- `tests/`: Added — the test suites, checkers, baselines and routing fixtures, moved from the git-ignored `workspace/`; paths updated
- `tests/run_all.py`: Added — runs every suite and checker in two lanes; suites that share the routing cache or read `standards/` run one after another; fails if a `test_*.py` file is not listed
- `tests/test_cook_hook.py`, `tests/test_cook_stack.py`: Fixed — no longer look for Go in an old temporary folder; use `COOK_GO_BIN`, and the hook test then falls back to `go` on PATH
- `tests/test_cook_detect.py`: Fixed — the timeout test allows 5 seconds, not 1, so a busy machine cannot fail it
- `ARCHITECTURE.md`: Added — how to run the tests
- `scripts/cook_route.py`, `vocab/tag-vocabulary.json`: Changed — comments name the new paths

### [52] — cook v1.15.0: feature flags and event tracking (release)

cook v1.15.0 is ready: feature flag, experiment and product analytics tasks get their own rules, whichever vendor the project uses.

Spec: v1.15.0-plan (workspace/update/v1.15.0-plan.md)

- `scripts/cook_stack.py`: Changed — `COOK_VERSION` 1.15.0
- `RELEASES.md`: Added — v1.15.0 notes
- Tags: `v1.15.0`

### [51] — Rules for feature flags and event tracking, in any project

Tasks that touch feature flags, experiments or product analytics now get rules written for them, whichever vendor the project uses. cook recognises them from the task's words or from the SDK a touched file uses, so a command-line flag or a click handler does not trigger them.

Spec: v1.15.0-plan (workspace/update/v1.15.0-plan.md)

- `standards/global/refs/feature-flags.md`: Added — access, client data, safe defaults, loading, stable IDs, experiments, tests and cleanup; new flag `--feature-flags`
- `standards/global/refs/event-tracking.md`: Added — consent on web and mobile, personal data, identity, correct counts and delivery; new flag `--event-tracking`
- `vocab/tag-vocabulary.json`: Added — `feature-flags` and `event-tracking` tags, with no bare `flag`, `event`, `track` or `analytics` alias
- `scripts/cook_route.py`: Added — `sdk_concerns`, which reads touched JS, TS, Vue, Python, Dart, Swift and Go files for a flag or analytics SDK
- `scripts/cook_cache.py`: Changed — `derive_concerns` takes the project and adds the SDK concerns to the signals and the cache key
- `standards/global/_INDEX.md`, `SKILL.md`, `install.sh`, `README.md`, `ARCHITECTURE.md`, `FLAG-LIST.md`: Changed — list the new files
- `refs/protocol-manual.md`, `FLAG-LIST.md`: Fixed — the concern count was still 7 and left out monitoring

### [50] — cook v1.14.0: Vue, Electron, Tauri, MySQL and SQLite (release)

cook v1.14.0 is ready: Vue, Electron, Tauri, MySQL and SQLite tasks get their own rules, and an unidentified database no longer gets PostgreSQL advice.

Spec: v1.14.0-plan (workspace/update/v1.14.0-plan.md)

- `scripts/cook_stack.py`: Changed — `COOK_VERSION` 1.14.0
- `RELEASES.md`: Added — v1.14.0 notes
- Tags: `v1.14.0`

### [49] — Rules for Vue, MySQL, SQLite, Electron and Tauri, and one file per database engine

Vue, Electron and Tauri tasks now get rules written for them, and React rules stay out of files that are not React's. MySQL and SQLite have full rule sets of their own. When cook cannot tell which database a project uses, it loads only the rules that hold for any engine and says so, where before it assumed PostgreSQL.

Spec: v1.14.0-plan (workspace/update/v1.14.0-plan.md)

- `standards/vue/`, `standards/electron/`, `standards/tauri/`: Added — three new shelves; new flags `--vue`, `--electron`, `--tauri`
- `standards/database/refs/mysql.md`: Added — MySQL 8.4 and 9.7, with MariaDB and PlanetScale exceptions; new flag `--database:mysql`
- `standards/database/refs/sqlite.md`: Changed — adds connection settings, backups, WAL, `STRICT`, `ALTER TABLE` limits and Turso
- `standards/database/SKILL.md`, `refs/postgresql.md`, `refs/migrations.md`, `refs/tooling.md`, `_INDEX.md`: Changed — PostgreSQL-only rules move to `refs/postgresql.md`; the shared files hold for every engine
- `scripts/cook_route.py`: Added — `db_engines`, `fit_engine_files`, `app_domains`, `skip_tags`; the content scan reads `.vue`
  - Removed — `db_engine`, `drop_wrong_engine`
- `scripts/cook_cache.py`: Changed — Vue, Electron and Tauri domain hints; `skip_tags` in the signals and the cache key
- `scripts/cook_run.py`: Changed — fits engine files in every mode; the envelope can say `engine_unknown`
- `scripts/cook_detect.py`: Changed — setup finds `vue-tsc` and checks `.vue` files on edit when the project's ESLint can read them
- `vocab/tag-vocabulary.json`: Added — `vue`, `electron` and `tauri` tags; MySQL, MariaDB and libSQL aliases
- `standards/supabase/refs/migrations.md`: Changed — points at the new home of the lock rules
- `SKILL.md`, `install.sh`, `README.md`, `ARCHITECTURE.md`, `FLAG-LIST.md`: Changed — list and route the new files

### [48] — cook v1.13.0: rules for five more tools (release)

cook v1.13.0 is ready: Python type checkers, Cypress, Sentry, Cloudflare and Kubernetes tasks get their own rules. Stacks: python 0.4.0.

Spec: v1.13.0-plan (workspace/update/v1.13.0-plan.md)

- `scripts/cook_stack.py`: Changed — `COOK_VERSION` 1.13.0
- `RELEASES.md`: Added — v1.13.0 notes
- Tags: `v1.13.0`, `stacks-python-v0.4.0`

### [47] — Rules for mypy and pyright, Cypress, Sentry, Cloudflare and Kubernetes

A task that touches one of these five tools now gets rules written for it, where before it got only general rules or, for Kubernetes, none. Cypress tests also stop getting Vitest and Jest advice, and Cloudflare D1 projects get the SQLite rules instead of the Postgres ones.

Spec: v1.13.0-plan (workspace/update/v1.13.0-plan.md)

- `stacks/python/refs/typecheckers.md`, `standards/typescript/refs/cypress.md`, `standards/global/refs/monitoring.md`: Added — mypy/pyright/basedpyright, Cypress, and error monitoring with a Sentry section
- `standards/cloudflare/`, `standards/kubernetes/`: Added — two new shelves
- `scripts/cook_route.py`: Added — `touches_kubernetes` (reads touched `.yaml`/`.yml` files), `touches_cloudflare` (config in the nearest package folder), `cypress_only`
  - Changed — Cypress files are left out of the content scan; a D1 binding counts as SQLite
- `scripts/cook_cache.py`: Changed — `kubernetes` and `cloudflare` domain hints
- `vocab/tag-vocabulary.json`: Added — `cloudflare`, `kubernetes` and `monitoring` tags; Cypress and type-checker aliases
- `stacks/python/`: Changed — stack 0.4.0; ships the new ref; dependency rule says to keep the project's own tools
- `standards/global/_INDEX.md`, `standards/typescript/_INDEX.md`, `SKILL.md`, `install.sh`, `README.md`, `ARCHITECTURE.md`, `FLAG-LIST.md`, `llms.txt`, `refs/protocol-manual.md`: Changed — list and route the new files; new flags `--cloudflare`, `--kubernetes`, `--monitoring`

### [46] — cook v1.12.3: SQLite data-loss warning and pyright fix (release)

cook v1.12.3 is ready: SQLite tasks get a warning about migrations that silently delete data, and correct pyright ignores are no longer blocked. Stacks: python 0.3.2.

Spec: v1.12.3-plan (workspace/update/v1.12.3-plan.md)

- `scripts/cook_stack.py`: Changed — `COOK_VERSION` 1.12.3
- `RELEASES.md`: Added — v1.12.3 notes
- Tags: `v1.12.3`, `stacks-python-v0.3.2`

### [45] — Warn before SQLite migrations delete data, and accept correct pyright ignores

SQLite tasks now get their first rules, starting with the one that matters most: rebuilding a table the wrong way silently deletes related rows, and Drizzle's generated migrations do this. The Python checks also stop blocking the correct way to silence a pyright error, and setup now notices mypy configured in `setup.cfg` instead of adding a second type checker.

Spec: v1.12.3-plan (workspace/update/v1.12.3-plan.md)

- `standards/database/refs/sqlite.md`: Added — table-rebuild order, the Drizzle warning, `BEGIN IMMEDIATE`, D1 exceptions
- `scripts/cook_route.py`, `scripts/cook_run.py`: Changed — a SQLite task loads that file in place of the PostgreSQL files
- `standards/database/_INDEX.md`, `standards/database/SKILL.md`, `vocab/tag-vocabulary.json`, `FLAG-LIST.md`, `install.sh`, `ARCHITECTURE.md`: Changed — route and list the new file; `--database:sqlite`
- `stacks/python/ast-grep/rules/no-file-suppression.yml`: Fixed — allow `# pyright: ignore[rule]` and `# pyright: strict`; whole-file switches stay blocked
- `stacks/python/ast-grep/rules/suppression-needs-reason.yml`: Fixed — a pyright ignore needs a reason too
- `stacks/python/SKILL.md`: Changed — name the pyright form
- `scripts/cook_layer.py`, `scripts/cook_detect.py`: Fixed — find mypy in `setup.cfg`
- `stacks/python/fixtures/`: Added — one good and two bad pyright samples
- `stacks/python/stack.json` and config headers: Changed — python stack 0.3.2

### [44] — cook v1.12.2: no more Postgres rules on MySQL, or React tools on Vue (release)

cook v1.12.2 is ready: MySQL and SQLite tasks no longer get Postgres rules, and Vue and other non-React projects are no longer offered React tools.

- `scripts/cook_stack.py`: Changed — `COOK_VERSION` 1.12.2
- `RELEASES.md`: Added — v1.12.2 notes
- Tag: `v1.12.2`

### [43] — Stop Postgres rules on MySQL and SQLite, and React tools on Vue

cook gave wrong advice in two places. MySQL and SQLite tasks were handed Postgres rules, and setup offered its React tools to Vue, Svelte and other non-React projects. Both now stop. MySQL and SQLite tasks get cook's general rules only until they have rules of their own.

- `scripts/cook_route.py`: Added — `db_engine` (task text, then touched `.sql` files, then the nearest ORM config or driver package) and `drop_wrong_engine`; unknown or mixed evidence keeps the database shelf, and SQLite as a dev dependency does not count (usually a test stand-in)
- `scripts/cook_run.py`: Changed — auto routing drops the PostgreSQL files on a MySQL or SQLite task, reports them as `engine_skipped`, and never serves a cached entry that holds them; explicit flags are unchanged
- `scripts/cook_stack.py`: Fixed — `web` no longer matches a project with another UI framework and no React; the "no stack" message stops suggesting it
- `scripts/cook_pieces.py`: Changed — say why the web stack is not recommended
- `ARCHITECTURE.md`, `README.md`: Changed — describe both fixes

### [42] — The Dart tool kit is proven on a real Dart install

The Dart tool kit now passes its own test for the first time: it catches every deliberate mistake in the bad sample and leaves the good sample clean. Until now it had never been run, because Dart was not installed. This covers plain Dart; the Flutter version of the setup is not tested here.

- `kits/dart/bad/bad.dart`: Fixed — add `swallow`, a bare `catch` that hides the error, so `avoid_catches_without_on_clauses` fires (the lint skips a `catch` that throws the same error again)
- `kits/dart/check.py`: Changed — replace the UNPROVEN note with the proven date and versions (Dart SDK 3.14.4, lints 6.1.0); reword the skip message
- `kits/dart/pubspec.lock`: Added — pin the `lints` version the test uses
- `.gitignore`: Added — ignore `.dart_tool/` (generated, holds local paths)

## 2026-12-21

### [41] — cook v1.12.1: Python rules read true with or without setup (release)

cook v1.12.1 is ready: the Python rules read true in every Python project, with every safety rule written out. Stacks: python 0.3.1.

Spec: v1.12.1-plan, phase 3 (workspace/update/v1.12.1-plan.md)

- `scripts/cook_stack.py`: Changed — `COOK_VERSION` 1.12.1
- `RELEASES.md`: Added — v1.12.1 notes
- Tags: `v1.12.1`, `stacks-python-v0.3.1`

### [40] — Python rules read true with or without setup

The Python rules now read true in every Python project, not only in ones that ran stack setup. Safety rules that used to exist only as "the stack checks this" are now written out as plain "never do this" rules, so they still apply where the stack's tools are missing. Instructions that assumed uv or the stack's test setup now say when they apply. No rule was dropped.

Spec: v1.12.1-plan, scopes S1–S4 (workspace/update/v1.12.1-plan.md)

- `stacks/python/refs/api.md`: Changed — new rule 0 states every check the stack runs (debug mode, CORS with credentials, commit after `yield`, `TestClient` outside `with`, blocking calls in `async def`, SQL from strings, `on_event`, `Annotated` dependencies) and every security version floor from `pyproject.toml`; `jwt.decode` names `algorithms`; `max_body_size` must be set
- `stacks/python/refs/data.md`: Changed — the checked patterns are rules; marimo and nbstripout conditional
- `stacks/python/refs/ai.md`: Changed — no `eval`/`exec`/`pickle`/`shell=True` on untrusted data; never force `tool_choice` (`any` or `tool`); no `respx`, `pytest_httpx`, `tiktoken`
- `stacks/python/SKILL.md`: Changed — title and description for any project; checks and protected files conditioned on the cook stack; dependencies through the project's package manager; timeouts for every client; settings and scripts conditional on pydantic and uv; tests never touch the network; async plugin and `criterion` mark conditional
- `stacks/python/stack.json` and every config header: Changed — python stack 0.3.1
- Note: the four files are 11.7 KB (was 11.0 KB, +6.5%), just over the plan's +5% cap; the extra is the restored version floors and the full `tool_choice` ban

### [39] — cook v1.12.0: Python rules reach every Python task (release)

cook v1.12.0 is ready: a Python task gets cook's Python rules in any project, and a project that ran setup keeps its own copy without loading the rules twice.

Spec: v1.12.0-plan, phase 5 (workspace/update/v1.12.0-plan.md)

- `scripts/cook_stack.py`: Changed — `COOK_VERSION` 1.12.0
- `RELEASES.md`: Added — v1.12.0 notes
- Tag: `v1.12.0`

### [38] — Python rules reach every Python task

A Python task now gets cook's Python rules in any project, not only in projects that ran stack setup. The rules stay in one place, the Python stack, so the two can never drift apart. A project that already ran setup keeps its own copy, and cook does not load the rules a second time.

Spec: v1.12.0-plan, phases 1–4 (workspace/update/v1.12.0-plan.md)

- `scripts/cook_route.py`: Added — `STACK_SHELVES` (allow-list, only `python`): a domain with no `standards/<d>/` is read in place from `stacks/<d>/`; `shelf_base`, `shelf_domains`, `project_copies`, `drop_project_copies`
  - Changed — content signals are scanned per extension (`content_tokens_by_ext`): stack signals only in `.py`/`.pyi`, every other shelf's signals in JS/TS files as before, each group with its own 200-file cap
- `stacks/python/_INDEX.md`: Added — routing index, read in place, never copied by setup (`api` on `content:fastapi`, `data` on polars/pandas/numpy/duckdb, `ai` on anthropic)
- `vocab/tag-vocabulary.json`: Added — `python` tag → `domain:python`; aliases taken from the stack rules only; words other languages share (`anthropic`, `uv`, `dataframe`, `TestClient`) never route Python on their own
- `scripts/cook_cache.py`: Changed — a `.py`/`.pyi` file is the `python` domain hint (no manifest signal, so `pyproject.toml` never adds Python to a web task); `--python:<ref>` sub-flags are read from the stack's refs; `project_copies` is in the signals and the cache key only when a touched file points at that shelf, so web tasks keep their keys
- `scripts/cook_run.py`: Changed — every path that compiles leaves out stack files the project already holds (`.claude/skills/cook-<d>/`) and says so in `project_copies`; the cached-entry gap check does the same, so the repeat run is a hit; a cached entry that still holds a copied shelf's files is stale
- `scripts/cook_telemetry.py`: Changed — groups `stacks/<d>/...` paths like `standards/<d>/...`
- `scripts/check_index_routes.py`, `scripts/gen_install_files.py`, `install.sh`: Changed — check and ship `stacks/python/_INDEX.md`
- `README.md`, `ARCHITECTURE.md`, `FLAG-LIST.md`, `SKILL.md`: Changed — Python domain, `--python` flags, stack shelves
- Follow-up: 24 statements in the Python rules assume stack tooling (for example "the stack already checks …" or "sockets are blocked"). They read false without setup. A later release should reword them; the audit is in the plan.

## 2026-12-20

### [37] — cook v1.11.0: Go stack and security rules built from your code (release)

cook v1.11.0 is ready: Go projects get a pre-built stack, and setup adds security rules for the risk areas a project's code actually uses. Stacks: go 0.1.0 (new).

Spec: v1.11.0-plan (workspace/update/v1.11.0-plan.md)

- `scripts/cook_stack.py`: Changed — `COOK_VERSION` 1.11.0 (v1.10.0 had left it at 1.9.1)
- `RELEASES.md`: Added — v1.11.0 notes, and the missing v1.10.0 notes
- Tags: `v1.11.0`, `stacks-go-v0.1.0`

### [36] — Security rules built from your code

Setup now adds security rules for risk areas only some projects have. It scans the code once, and when it finds the area (HTML templates, JWT tokens, CORS, GORM), it adds the matching rule as one more security row, showing the line that triggered it. Like every security rule, you can turn it off. The Go stack has four such rules today.

Spec: v1.11.0-plan, scope 2 (workspace/update/v1.11.0-plan.md)

- `stacks/go/floor/candidates/`: Added — four candidate rules (`jwt-parse-unverified`, `template-unescaped-variable`, `cors-wildcard-credentials`, `gorm-sql-string-building`), each with a `when/` trigger (the library import) and rule tests; `fixtures/candidates/` and `test.mjs` prove each fires only on its own code and none on the good project
- `scripts/cook_detect.py`: Added — `floor_candidates`: one read-only ast-grep scan of rules and triggers, returns where each area is used and matched
- `scripts/cook_stack.py`: Changed — `candidate_ops` copies a triggered candidate next to the base floor rules; a candidate in the lock stays on `update` (an off one stays off); evidence goes to the setup table only
- `scripts/cook_pieces.py`: Changed — a candidate row says "built from your code" with its line; labels for the new rules
- `stacks/stack.schema.json`, `stacks/SPEC.md`, `scripts/check_stacks.py`: Added — `floor.candidates`; every candidate needs a trigger and must not repeat a base rule
- `scripts/gen_install_files.py`, `install.sh`, `README.md`, `ARCHITECTURE.md`: Changed — ship and describe the candidates

### [35] — Go stack 0.1.0: cook can now set up Go projects

Go projects get a pre-built cook stack, like web and Python: go vet, golangci-lint with the security and HTTP linters turned on, go test, govulncheck, and a security floor that catches SQL built from strings, shell commands, switched-off TLS checks and missing timeouts. It installs nothing, and a project that already has its own golangci-lint config keeps it: cook lists the linters it leaves off instead of replacing it.

Spec: v1.11.0-plan, scope 1 (workspace/update/v1.11.0-plan.md)

- `stacks/go/`: Added — `stack.json` (language `go`, version 0.1.0), `.golangci.yml` (golangci-lint v2: standard set plus gosec, noctx, bodyclose, sqlclosecheck, rowserrcheck, errorlint, nilerr, contextcheck, usetesting, nolintlint; gofmt and goimports), `SKILL.md` (11 rules no tool checks), six ast-grep floor rules with rule tests, and a proof (`test.mjs`, one good project and 17 bad fixtures)
- `stacks/stack.schema.json`, `stacks/SPEC.md`: Changed — `language` accepts `go`; new "Go stacks" section (installs nothing, lint config never layered, `audit` needs the network)
- `scripts/cook_stack.py`: Changed — Go parts use the `go` command as package manager and install nothing; setup stops when `go`, `golangci-lint` or `ast-grep` is missing or older than the stack's `targets`
- `scripts/cook_layer.py`: Added — `_plan_go`: keeps a project's own `.golangci.*` (golangci-lint cannot combine two configs), reports the cook linters it leaves off, and adds one `differences` row per missing linter
- `scripts/cook_pieces.py`: Changed — `go` is a pre-built starting point with its own labels; the commands every go.mod gets by default no longer make a Go part count as "hybrid"
- `install.sh`, `README.md`, `ARCHITECTURE.md`, `FLAG-LIST.md`: Changed — list the Go stack and its files

### [34] — cook v1.10.0: the other-language rule fixes are complete (release)

cook v1.10.0 is ready: the rule fixes for Swift, macOS, Supabase, GraphQL, Dart and Flutter are all in. The web-language fixes had already shipped in earlier releases, and this release adds the last missing rule, no new CocoaPods dependencies.

Spec: v1.10.0-plan (workspace/update/v1.10.0-plan.md)

- `CHANGELOG.md`: entry [34]
- Tag: `v1.10.0`

### [33] — Swift rules: no new CocoaPods dependencies

Agents writing Swift will no longer add new CocoaPods dependencies. CocoaPods stopped accepting new or updated pods on 2 December 2026, so a new pod can never get a security fix; Swift Package Manager is the safe choice. This closes the last open item of the other-language rule fixes.

Spec: v1.10.0-plan (workspace/update/v1.10.0-plan.md)

- `standards/swift/refs/tooling.md`: Added — rule "add no new CocoaPods dependencies; use Swift Package Manager", in the Dependencies and CI section; `last_reviewed` set to 2026-12-20

### [32] — Add the AGENTS.md commit rule back

Coding agents that read `AGENTS.md` instead of `CLAUDE.md` now get the same instruction to write commits in the kermit style, with a changelog entry in the same commit.

- `AGENTS.md`: Added — the kermit commit rule, wrapped in `<!-- kermit -->` markers

## 2026-12-19

### [31] — Web stack 0.5.0: a browser test for the main journey

Unit tests run in a simulated browser, so they miss a button that is covered or not connected in the real app. The web stack now brings Playwright, which clicks through the running app in a real browser. A project with no browser test yet still passes; a harness that requires one checks for it separately.

Spec: Heph v0.1.2 plan, section 11 (private, in the Heph repo)

- `stacks/web/stack.json`: Changed — version 0.5.0; `@playwright/test`, `e2eFiles`, commands `e2e` and `e2eSetup`, protected `playwright.config.*`, `.gitignore` lines for `test-results/` and `playwright-report/`, all in the `tests` piece
- `stacks/web/playwright.config.ts`: Added — chromium only, starts Vite on port 4199, `forbidOnly`, no retries, plain list output
- `stacks/web/tsconfig.json`: Changed — includes `e2e`
- `stacks/web/eslint.config.js`, `stacks/web/layer/eslint.base.mjs`: Changed — ignore Playwright output; React hook rule off in `e2e/`, where a fixture's `use` is not a hook
- `stacks/web/SKILL.md`: Added — rules 18 and 19, on browser tests, and what a project with its own Playwright config or `tsconfig.json` must set
- `stacks/web/test.mjs`, `stacks/web/fixtures/e2e/`: Added — proves the empty project, the passing page, the covered button, `test.only` and a missing `await`
- `stacks/stack.schema.json`, `stacks/SPEC.md`: Added — `e2eFiles` (needs `commands.e2e`), `e2e` and `e2eSetup`
- `install.sh`, `README.md`, `ARCHITECTURE.md`: Changed — list the new file and tool

## 2026-12-18

### [30] — cook v1.9.1: guard switch and cache clean-up

Turning off the guard on the user's own lint configs now really lets the agent edit them, and the routing cache no longer loses entries when two cook runs write at once.

Spec: v1.9.0-plan known limits (workspace/update/v1.9.0-plan.md)

- `scripts/cook_hook.py`: Fixed — `own_config_released()`: with `guard.configs` off, a file listed in the part's `guardFiles` (else the known config names) is not denied even when a wider stack glob such as `tsconfig*.json` matches; cook-created configs stay guarded
- `scripts/cook_cache.py`: Fixed — `atomic_write` uses a per-writer temp file (`tempfile.mkstemp`); new `routing_lock()` (fcntl, `.agent-skills/routing.json.lock`) wraps the read-modify-write in `do_write` and `heal`; 40 parallel writes keep 40/40 entries (was 17/40)
- `scripts/cook_stack.py`: Changed — `COOK_VERSION` 1.9.1
- `RELEASES.md`: Added — v1.9.1 notes
- Test-only (workspace, gitignored): `test_payload_cache.py` passes the compiler's degraded list to `write` like `cook_run.py` does (P2.3 fixed; stale fixture names deleted Next.js refs); `test_cook_hook.py` covers the guard fix

### [29] — cook v1.9.0: choose your stack, piece by piece (release)

cook v1.9.0 is ready: setup reads the project first, recommends a stack per part, and lets people take all, some or none of it, in a recommended mode or a custom menu. Stacks move to web 0.4.0 and python 0.3.0.

Spec: v1.9.0-plan (workspace/update/v1.9.0-plan.md)

- `CHANGELOG.md`: entry [29]
- Tags: `v1.9.0`, `stacks-web-v0.4.0`, `stacks-python-v0.3.0`

### [28] — cook v1.9.0: choose your stack, piece by piece

Setup becomes a conversation the user steers: cook reads the project first, recommends a stack per part, and shows one table with a row for every piece, so the user can take all of it, some of it, or none of it. The user's own settings win unless they say otherwise, and a second, custom mode lets them pick every piece from a menu. Mobile folders (Flutter, Dart, Swift, Android, React Native) are now found and set up from their own tools.

Spec: v1.9.0-plan (workspace/update/v1.9.0-plan.md)

- `scripts/cook_pieces.py`: Added — pure pieces model: recommendation (pre-built / custom / hybrid), rows with ADD/KEEP/ASK/OFF/SKIP, dependency drops, 5-question cap, fixed-width table and summary, custom-mode menu with rounds, choices-file validation, prefs
- `scripts/cook_stack.py`: Changed — setup/update run through the table; new flags `--off`, `--use-cook`, `--prefs`, `--choices`, `--width` (setup + update), `--custom`, `--menu` (setup), `status --differences`
  - lock v2 (`setupMode`, `start`, `pieces`, `off`, `origin`, `guardFiles`, `issues`, `overrides`); v1 locks still read and upgrade on next apply
  - ask-first rows for the TS 6 alias swap and overlapping hooks; floor rules off only by explicit user flag; `remove` restores overrides; `update` offers new parts; `COOK_VERSION` 1.9.0
- `scripts/cook_detect.py`: Changed — mobile part kinds and checks, `format` slot and wider script names, `prove_other`, `read_harness`, `count_issues`, `floor_evidence`, `kit_suggestions`
- `scripts/cook_layer.py`: Changed — `differences` ranked security/correctness/clash/style; `use_cook` / `apply_override` with undo records; `plan()` output unchanged
- `scripts/cook_hook.py`: Changed — per-part `off` honoured (hook.pre, guard.configs, hook.post, hook.stop; `.cook/**` always protected), `needed_events`, origin-aware noise handling for hybrid parts, end-of-turn format check, Dart/Flutter/Swift/SwiftLint/swift-format/Gradle parsing
- `stacks/*/stack.json`, `stacks/stack.schema.json`, `stacks/SPEC.md`, `scripts/check_stacks.py`: Changed — `pieces` map (every file/package/command in exactly one piece, `needs`); web 0.4.0, python 0.3.0; config file headers bumped to match
- `stacks/*/test.mjs`: Fixed — own temp folder per run, resolved real path (macOS `/var` link)
- `refs/protocol-setup.md`: Added — agent setup protocol (prefs from CLAUDE.md/AGENTS.md, table, ASK rows, custom menu rounds, floor and `--use-cook` rules)
- `SKILL.md`: Changed — setup line points to the setup protocol
- `standards/swift/refs/tooling.md`: Added — `.swift-format` config block (read by the swift-format kit)
- `scripts/gen_install_files.py`, `install.sh`: Changed — ship `cook_pieces.py`, `protocol-setup.md` and the Dart / Apple kit files
- `README.md`, `RELEASES.md`, `ARCHITECTURE.md`, `FLAG-LIST.md`: Changed — setup docs rewritten around the table and the two modes; v1.9.0 notes
- Follow-up: Flutter, Gradle and React Native proofs used stand-in tools; `test_payload_cache` P2.3 fails independently of this change; cook_cache concurrent writes need a lock

## 2026-12-17

### [27] — cook v1.8.0: one setup for repos with several parts

This release packages the v1.8.0 work: setup covers repos with several parts in one plan, using cook's stacks where they fit and custom stacks built from each folder's own tools elsewhere. Stack versions are unchanged (web 0.3.0, Python 0.2.0).

Spec: v1.8.0-plan (workspace/update/v1.8.0-plan.md)

- `RELEASES.md`: Changed — v1.8.0 notes dated 2026-12-17 (no longer draft)
- `README.md`: Changed — release banner for v1.8.0

### [26] — cook v1.8.0 (draft): one setup for repos with several parts, including languages cook has no stack for

Setup now works on repos that mix languages or hold several projects, such as a React front end with a Go back end. cook uses its own stack where one fits. Everywhere else it builds checks from the tools the folder already uses, and runs each one once to make sure it works before saving it. One plan covers the whole repo, and each edit is then checked by the tools of the folder it belongs to. A folder with no tools is skipped and reported, never guessed. A custom stack belongs to its own repo and is refused if copied elsewhere. Single-project repos behave exactly as in v1.7.0.

Spec: v1.8.0-plan, decisions E1–E4 and F1–F4 (workspace/update/v1.8.0-plan.md)

- `scripts/cook_detect.py`: Added — `find_parts` (root, top-level folders, `apps/*`, `packages/*`, `services/*` with a project file; workspace roots and non-root `requirements*.txt` excluded), `detect` (Make/Task targets, package.json scripts, Go, Cargo, pyproject tools → command slots), `prove` (runs each candidate once offline with temp caches; drops ones that can't run; tests never run; lists leftovers)
- `scripts/cook_stack.py`: Changed — several parts per repo; custom stacks in `.cook/stacks/<slug>/stack.json` with unique slugs; `--part ROOT=STACK|custom|skip`; per-part package manager; lock gains `source`, `customStack`, `repoIds` (v1.7.0 locks unchanged); `status` refuses foreign custom stacks and names a cook stack that now fits (F2); `update` re-proves custom parts; skill files of sub-parts go to the repo root; `COOK_VERSION` 1.8.0
- `scripts/cook_hook.py`: Changed — `repo_ids` / `same_repo` (git or path match; shallow clones allowed); custom parts run only in their own repo; `.cook/**` protected inside every part; Go (vet, gofmt) and cargo output parsed; tool chatter from custom parts no longer counted as errors
- `scripts/check_stacks.py`, `stacks/stack.schema.json`, `stacks/SPEC.md`: Changed — custom stack shape and rules, `--custom PATH`, type unions in the validator, "Parts in v1.8.0" and "Custom stacks" in the spec
- `SKILL.md`, `refs/protocol-cook.md`, `FLAG-LIST.md`: Changed — `--part` passed through `/cook --setup` (byte budgets 9/9)
- `README.md`, `ARCHITECTURE.md`, `RELEASES.md`, `install.sh`: Changed — docs for repos with several parts, v1.8.0 draft notes, `cook_detect.py` shipped (165 entries)
- Gates: test_cook_detect 50, test_cook_stack 75 (1 skip), test_cook_hook 57, test_cook_layer 36, test_check_stacks 14, test_cook_run 382/382, check_stacks 2/2; real-session proof gates 1, 2, 4, 5, 6 pass, gate 3 fixed and re-checked (workspace/update/v1.8.0-proof.md)
- Follow-up: limits L1–L7 recorded in workspace/update/v1.9.0-plan.md

### [25] — cook v1.7.0: set up a project with one command

This release packages the v1.7.0 work: `/cook --setup` (or "set up this project with cook") shows a plan, and on a yes adds the stack's tools, a security floor and Claude Code checks that run while the agent works. Existing projects keep their settings, and setup can be undone exactly. Web stack 0.3.0 and Python stack 0.2.0 ship with it.

Spec: v1.7.0-plan (workspace/update/v1.7.0-plan.md)

- `RELEASES.md`: Changed — v1.7.0 notes dated 2026-12-17 (no longer draft); stack versions and linter protection listed
- `README.md`: Changed — release banner for v1.7.0

### [24] — Web stack 0.3.0 and Python stack 0.2.0

Both stacks changed in v1.7.0 (security floor, layering, new manifest fields, Python fixes), so they get new version numbers. That lets cook's `status` and `update` tell an older setup from the current one.

Spec: v1.7.0-plan (workspace/update/v1.7.0-plan.md)

- `stacks/web/stack.json`, config and layer headers: Changed — version 0.2.0 → 0.3.0
- `stacks/python/stack.json`, config, rule and layer headers: Changed — version 0.1.0 → 0.2.0
- `stacks/SPEC.md`: Changed — `language` note reads "web 0.2.0 and earlier"

### [23] — cook v1.7.0 (draft): "set up this project with cook" in one command, with automatic checks

An agent can now set up a web or Python project with a single cook command, or with `/cook --setup`. It shows a preview first and changes nothing until the user says yes. Setup adds the stack's tools and turns on Claude Code checks: lint after every edit, protected config files the agent can't loosen, and a warn-only summary at the end of each turn. Existing projects keep their own settings: cook layers its settings underneath, adds a small security floor the project can't switch off, and never installs a second linter. Undo puts every file back exactly. All of this was proven end to end in real Claude Code sessions on four sample projects.

Spec: v1.7.0-plan Phases 0–5, decisions D1–D7 and P1–P4 (workspace/update/v1.7.0-plan.md)

- `scripts/cook_stack.py`: Added — `setup` / `status` / `update` / `remove`, dry run by default, `--apply` to write; detection, package manager from lockfile, uv version preflight, backups, `.cook/stack.lock.json`, Heph projects left alone
- `scripts/cook_hook.py`: Added — Claude Code hook runner: pre-edit protection, post-edit `lintFile` + floor, warn-only Stop summary to the user; repeated findings filtered
- `scripts/cook_layer.py`: Added — layering onto existing tsconfig / ESLint / ruff configs with byte-exact revert; other-linter detection; project linter configs protected
- `scripts/check_stacks.py`, `stacks/SPEC.md`, `stacks/stack.schema.json`: Added — stack manifest spec, JSON Schema and stdlib validator (reserves `parts[]` for v1.8.0)
- `stacks/web/floor/`, `stacks/python/floor/`: Added — ast-grep security floor, 7 rules each, with rule tests
- `stacks/web/layer/`, `stacks/python/layer/`: Added — base configs a project extends
- `stacks/web/stack.json`, `stacks/python/stack.json`: Changed — `detect`, `fileGlobs`, `protectedFiles`, `gitignore`, `layer`, `floor`, `installTools`, floor commands
  - Fixed — Python lint runs every tool instead of stopping at the first failure; web `lintFile` ignores files ESLint skips
- `stacks/python/pyproject.toml`: Changed — packaging off by default (setup turns it on for a `src/<pkg>/` layout); tests import from `src/` and the root
- `scripts/gen_install_files.py`, `install.sh`: Changed — ship the runtime parts of `stacks/`
- `SKILL.md`, `refs/protocol-cook.md`, `FLAG-LIST.md`: Changed — Setup step and `/cook --setup`
- `README.md`, `ARCHITECTURE.md`, `RELEASES.md`: Changed — "Set up a project", new scripts and layout, v1.7.0 draft notes

### [22] — Tidy-up: no false "auto-generated" labels, and the old Codex folder stays hidden

Four rule index files claimed a script generated them, which could stop someone from fixing them by hand. No such script exists, so the label is gone. A leftover Codex settings folder reappeared after Codex support was removed; git now ignores it again.

Spec: v1.6.1-plan (workspace/update/v1.6.1-plan.md)

- `standards/{dart,flutter,graphql,supabase}/_INDEX.md`: Changed — removed the false "AUTO-GENERATED … do not edit manually" header
- `.gitignore`: Changed — ignores `.codex/`

### [21] — cook v1.6.0: half the rules, the same catch rate, and tools that enforce the rest

This release packages the v1.6.0 compression. Agents read about 40% less per task and the blind test still catches all 36 planted bugs. About 70 rules now live in lint and build checks, with tool kits for seven libraries, web stack 0.2.0 and a new Python stack. cook now targets Claude Code only.

Spec: v1.6.0-plan Phase 6 (workspace/update/v1.6.0-plan.md)

- `RELEASES.md`: Added — v1.6.0 release notes in plain English
- `README.md`: Changed — release banner for v1.6.0

### [20] — Two rules restored or tightened after the final quality checks

The final checks found two places where the compressed rules nudged agents the wrong way. The rule against TypeScript syntax that Node.js cannot run directly is back in the always-loaded TypeScript file, because the tool kit that enforces it only helps projects that run it. The Supabase advice to read roles through a privileged helper now says that is only for the one case that needs it; otherwise a plain helper is safer.

Spec: v1.6.0-plan Phase 6 (workspace/update/v1.6.0-plan.md)

- `standards/typescript/SKILL.md`: Changed — restores "write only syntax that type stripping can erase" (runtime `namespace`, constructor parameter properties, `import x = require()`); the blind eval missed parameter properties without it
- `standards/supabase/refs/rls.md`: Changed — `security definer` role helpers only when a policy would otherwise recurse; otherwise an invoker helper or inline `exists`

### [19] — Tool kits for Node.js, TypeScript, Next.js, GraphQL and CSS, and 64 rules move from prose to tools

Five more rule libraries now come with a ready-to-copy tool setup and samples that prove each check fires. Lint and build checks now enforce 64 rules that agents used to read as text: floating promises, sync file calls and `process.exit` in Node.js; unsafe TypeScript; Next.js image and font rules plus build-time checks; GraphQL naming and breaking-change detection; and CSS browser-support, accessibility and logical-property checks. Building the kits corrected two facts: `graphql-inspector diff` has no `--fail-on-breaking` flag (it fails on breaking changes by default), and `next build` only catches synchronous `params` when props use the generated `PageProps` type.

Spec: v1.6.0-plan Phase 4 (workspace/update/v1.6.0-plan.md)

- `kits/_lib.mjs`, `kits/nodejs/`, `kits/nextjs/`, `kits/graphql/`, `kits/css/`: Added — configs, good/bad samples and `check.mjs` (nodejs 17/17, nextjs 4/4 lint + 3/3 build, graphql 7/7 lint + 7/7 diff, css 14/14)
- `standards/typescript/SKILL.md`, `refs/tooling.md`: Changed — 16 rules now enforced by typescript-eslint `strictTypeChecked`
- `standards/nodejs/SKILL.md`, `refs/tooling.md`: Changed — 5 rules enforced by eslint-plugin-n and typescript-eslint
- `standards/nextjs/SKILL.md`, `refs/app-router.md`, `refs/styling-and-optimization.md`, `refs/tooling.md`: Changed — 6 rules enforced by `eslint-config-next` and `next build`; run `next typegen` before type-aware lint
  - Fixed — type props with `PageProps`/`LayoutProps` so `next build` catches unawaited `params`
- `standards/graphql/SKILL.md`, `refs/tooling.md`: Changed — 18 rules enforced by graphql-eslint and graphql-inspector; operation rules moved out of the schema block; `input-name` needs `caseSensitiveInputType: false`
  - Fixed — `graphql-inspector diff` fails on breaking changes by default; `--fail-on-breaking` does not exist
- `standards/css/SKILL.md`, `refs/architecture.md`, `refs/layout.md`, `refs/theming.md`, `refs/tooling.md`: Changed — 19 rules enforced by Stylelint 18, use-baseline, a11y and Sass fatal deprecations

### [18] — First Python stack (0.1.0): tools enforce the Python rules, with proof

Python projects get a tool-enforced setup for scripts, data work, web APIs and AI calls. Ruff, the ty type checker, ast-grep and pytest catch every one of 55 planted mistakes in the bad samples; without the stack's settings, 37 of them would pass silently. Install guards refuse unsafe library versions and the abandoned `python-jose`. The written rules shrink to about 780 tokens loaded on every task. It cannot be used from Heph until Heph understands Python stacks (new manifest fields, listed in the report).

Spec: v1.3.0-plan Phase 3a; v1.6.0-plan Phase 3 (workspace/update/)

- `stacks/python/stack.json`: Added — manifest with `language: "python"`, `commands.install` (`uv sync --locked`), `audit`, `testByTag`, `protectedFiles`, `gitignore`
- `stacks/python/pyproject.toml`, `conftest.py`, `sgconfig.yml`, `ast-grep/rules/*.yml` (12): Added — Ruff banned-API list with "use instead" messages, ty all-errors, pytest 9 strict native config, coverage 80%, uv cooldown and security-floor constraints
- `stacks/python/SKILL.md`, `refs/api.md`, `refs/data.md`, `refs/ai.md`, `MIGRATION.md`: Added — only the rules no tool checks; AI facts checked against current Claude API docs
- `stacks/python/fixtures/`, `test.mjs`: Added — one good project, 60 bad samples, 4 refused installs; all pass

### [17] — Tool kits for Swift, Apple and database migrations, with proof they work

Three rule libraries now come with a ready-to-copy tool setup and a small sample that proves each check fires. SwiftLint catches unsafe Swift and outdated SwiftUI; a release-check script blocks Mac builds that ship debugging access or switch off hardened runtime; Squawk blocks database migrations that would lock a busy table. Seven written rules moved into these tools. Building the kits also exposed one wrong fact: `now()` as a column default does not rewrite the table. The Dart/Flutter kit is written but unproven, because the Dart SDK is not installed here, so its rules stay as prose.

Spec: v1.6.0-plan Phase 4 (workspace/update/v1.6.0-plan.md)

- `kits/swift/`, `kits/apple/`, `kits/database/`: Added — good/bad samples and `check.py`; SwiftLint 0.65 custom rules (reasonless disables, `PreviewProvider`, `ObservableObject`, `NavigationView`, fixed font sizes, unlabelled controls), Swift 6 data-race check, release `.xcconfig` and signing check, Squawk 2.75.0 (`squawk-cli` via npx)
- `kits/dart/`: Added — `analysis_options.yaml` and samples, unproven (skips without the Dart SDK)
- `standards/database/refs/tooling.md`: Added — the Squawk kit; loads on `.squawk.toml`
- `standards/database/SKILL.md`, `refs/migrations.md`, `_INDEX.md`: Changed — lock timeout, `CONCURRENTLY`, `NOT VALID`, volatile defaults and type changes now enforced by Squawk
  - Fixed — `now()` is stable, not volatile; examples now `gen_random_uuid()` and `clock_timestamp()`
- `standards/swift/refs/tooling.md`: Changed — reasonless-disable rule; `swiftc -typecheck` does not report data races
- `standards/apple/SKILL.md`, `refs/tooling.md`: Changed — `#Preview` rule enforced by the kit; release script fixed to fail on `get-task-allow`
- `standards/supabase/refs/tooling.md`: Changed — points to the Squawk kit
- `install.sh`: Changed — file list (kits are not installed)

### [16] — Asking for iOS or macOS loads the shared Apple rules, a cached rule set no longer ignores the task, and dropped minor rules are archived

Three loading fixes and a cleanup. An agent that asks for iOS or macOS rules by name now also gets the shared Apple rules, as it already did when cook chose automatically. A saved rule set is rebuilt when the task names something it lacks, so a task that says "React" no longer reuses a TypeScript-only set saved for the same files. The docs now list the current rule files, and the 388 minor rules dropped in this release are kept in `archive/v1.6.0/` for reference (not installed).

Spec: v1.6.0-plan Phase 5 and decision F1 (workspace/update/v1.6.0-plan.md)

- `scripts/cook_route.py`: Changed — `CO_SHELVES`: `--ios`/`--macos` co-load `apple` (bare, `:all`, or SKILL only with a ref flag); an explicit `--apple` turns it off; `--explain` names the co-load
- `scripts/cook_cache.py`: Changed — flag-run cache key bumped
- `scripts/cook_run.py`: Changed — on a cache hit, the task text is checked against the vocab; missing shelves or refs mark the entry stale with a `stale_reason`; envelope `payload` is now `path` and `bytes` only (duplicate `sections` dropped)
- `scripts/check_index_routes.py`: Changed — docstring names current refs
- `FLAG-LIST.md`: Changed — regenerated from disk; `--apple`, `--ai` added; `--architecture`, `--performance`, `--debug` and deleted refs removed
- `ARCHITECTURE.md`, `README.md`, `llms.txt`, `refs/protocol-cook.md`, `refs/protocol-manual.md`: Changed — Apple shelf, seven concern refs, envelope, cache-hit check, current shelf descriptions
- `archive/v1.6.0/<shelf>/minor.md` (13): Added — approved Minor drops with their original text and line

### [15] — Web stack 0.2.0: tools now enforce accessibility, test hygiene and suppression rules

Web projects that use cook's stack now get 19 more checks from tools instead of from written rules: accessibility basics, Testing Library and Vitest habits, decorators, and how lint warnings may be silenced. The stack's written rules drop from 25 to 17 and about a third of their size. Curated `export *` index files are now allowed, and the test sample no longer breaks the stack's own rule against stubbing `fetch`.

Spec: v1.6.0-plan Phase 3 (workspace/update/v1.6.0-plan.md)

- `stacks/web/eslint.config.js`: Changed — testing-library 7.16.3, `eslint-plugin-jsx-a11y-x` 0.2.1, `@vitest/eslint-plugin`, eslint-comments; unused disables and inline configs are errors; next-line disables with a reason only; `no-unsafe-type-assertion` off in tests; seven selector bans including decorators; `export *` allowed in `index.ts` barrels only
- `stacks/web/SKILL.md`: Changed — rules 2, 4, 16, 18, 19, 20 removed (tool-enforced); renumbered 1–17
  - Fixed — accessibility lint does support ESLint 10 (through the `jsx-a11y-x` fork)
- `stacks/web/MIGRATION.md`: Changed — 0.2.0 section with old-to-new numbering; stale accessibility and Oxlint notes fixed
- `stacks/web/fixtures/`: Changed — 19 new bad fixtures; good `index.ts` barrel and typed-mock pair; `fetch-user.test.ts` uses MSW 3
- `stacks/web/stack.json`, `test.mjs`, `tsconfig.json`, `vitest.config.ts`: Changed — version 0.2.0; `msw` dev dependency; harness names unused-disable reports

### [14] — cook is now built for Claude Code only

cook no longer installs itself for Codex or writes into Codex's settings. The installer, the docs and the run protocol now describe one harness, Claude Code, which keeps the setup simpler and the instructions shorter. Copies already on a machine under `~/.agents/skills/cook` or in `~/.codex/config.toml` are left untouched; remove them by hand if you no longer want them.

Spec: user request 2026-12-17 (Claude Code only)

- `agents/openai.yaml`: Removed — Codex agent manifest
- `install.sh`: Changed — Codex paths, symlink, config writer and `COOK_NO_CODEX` removed
- `README.md`, `SECURITY.md`, `ARCHITECTURE.md`, `llms.txt`: Changed — Claude Code only
- `refs/protocol-manual.md`, `refs/protocol-explicit.md`, `scripts/cook_run.py`: Changed — Codex wording removed
- `.gitignore`: Changed — Codex entries removed

### [13] — A shared Apple library replaces duplicated iOS and macOS rules, and the Apple rules shrink by half

Rules that apply to every Apple platform (Keychain, permissions, privacy manifest, signing, app lifecycle, Observation, localization, accessibility, Liquid Glass) used to be written twice, once for iOS and once for macOS. They now live once in a new `apple` library, which loads with either platform. The three libraries total about 12,500 tokens instead of 25,500. On a new hidden-bug test both today's rules and the rewrite find all 12 planted bugs in every run; the rewrite does it with a payload 38% smaller.

Spec: v1.6.0-plan Phase 2.5 (workspace/update/v1.6.0-plan.md)

- `standards/apple/SKILL.md`, `_INDEX.md`, `refs/tooling.md`: Added — shared Critical/Major rules for iOS and macOS; tooling holds the future release-settings and CI signing kit
  - Fixed — `@State` is a macro in Xcode 27 (lazy, once per view lifetime; default value plus `init` assignment is a compile error)
- `standards/ios/SKILL.md`, `refs/background-and-notifications.md`, `refs/distribution.md`, `refs/testing.md`: Changed — v1.6.0 format; iOS-only rules
  - Fixed — from April 2027 uploads need the iOS 27 SDK and the minimum target rises to iOS 15 (no macOS SDK floor is listed); Flutter scene support is 3.41+, Expo turns it on in SDK 58
- `standards/ios/refs/navigation-and-ui.md`, `privacy-and-accounts.md`: Added — merge the lifecycle, UI and iOS-only privacy refs
- `standards/ios/refs/app-lifecycle-and-navigation.md`, `privacy-and-permissions.md`, `ui-and-accessibility.md`: Removed — merged
- `standards/macos/SKILL.md`, `refs/sandbox-and-tcc.md`, `refs/distribution.md`, `refs/windows-and-scenes.md`: Changed — v1.6.0 format; undo merged into windows; Mac Dynamic Type stated plainly
- `standards/macos/refs/architecture-and-state.md`, `hig-conventions.md`, `localization.md`, `performance-accessibility.md`: Removed — moved to `apple` or `windows-and-scenes`
- `vocab/tag-vocabulary.json`: Changed — `ios` and `macos` also load `apple`; new `apple` tag for "Apple platforms"
- `standards/ios/_INDEX.md`, `standards/macos/_INDEX.md`, `install.sh`: Changed — routes and file list

### [12] — Shared, TypeScript and Node.js rules shrink by 51%, and the shared security floor grows

Every code task loads the shared rules, so this cut reaches every agent. The shared, TypeScript and Node.js libraries drop from about 22,400 tokens to 10,900. The always-loaded file now holds the security rules agents most often break: log injection, output encoding, SSRF and open redirects, safe randomness and certificate checks. A new short file covers apps that call AI models, and it loads only when the task mentions them. On a new hidden-bug test for a Node.js API the rewrite finds all 12 planted bugs in both runs, with a payload a third smaller.

Spec: v1.6.0-plan Phase 2.2 (workspace/update/v1.6.0-plan.md)

- `standards/global/SKILL.md`: Changed — v1.6.0 format; absorbs log injection, output encoding, SSRF and open redirect, the wider injection rule, CSPRNG, certificate verification, root-cause fixing and N+1
  - Fixed — return the same 404 for "missing" and "not yours" (a 403 leaks existence)
- `standards/global/refs/api-design.md`, `auth.md`, `crypto.md`, `security.md`, `cicd.md`, `error-handling.md`: Changed — trimmed; one home for the status-code table; audit logging (OWASP A09); OpenAPI 3.1+; `actions/setup-node@v7`
- `standards/global/refs/ai.md`: Added — rules for apps that call AI models (loads on the new `ai` tag)
- `standards/global/refs/architecture.md`, `debug.md`, `performance.md`: Removed — kept rules moved into `global/SKILL.md`
- `standards/typescript/SKILL.md`, `refs/security.md`, `refs/testing.md`, `refs/tooling.md`: Changed — v1.6.0 format; TS 7.0 stable with no API, 7.1 RC; Zod 4 `z.treeifyError`; `RegExp.escape`
- `standards/nodejs/SKILL.md`, `refs/runtime-safety.md`, `refs/tooling.md`: Changed — v1.6.0 format; Node 26 permission model and removals; shutdown ref now routes for server files
- `standards/nodejs/refs/async-errors.md`, `testing.md`: Removed — merged
- `vocab/tag-vocabulary.json`: Changed — new `ai` tag; `architecture`, `data-model`, `performance` and `debug` route nowhere (their refs are gone); `dartz`, `Isolate`, `ReceivePort` and `WidgetKeys` no longer load Flutter on pure Dart
- `standards/{global,typescript,nodejs}/_INDEX.md`, `install.sh`: Changed — routes and file list

### [11] — React and Next.js rules shrink by 51%, and Next.js facts move to 16.5

Agents writing React or Next.js now read about 11,200 tokens of rules instead of 23,000. A plain React task now loads one file of about 1,700 tokens instead of four files of about 5,000. The Next.js shelf collapses from 14 files to 8, with one home each for caching, Server Actions, the proxy and the security patch floor. On the hidden-bug test both still find all 12 planted bugs in every run, with payloads 33–47% smaller.

Spec: v1.6.0-plan Phase 2.3 (workspace/update/v1.6.0-plan.md)

- `standards/react/SKILL.md`: Changed — v1.6.0 format; absorbs the critical hooks, performance and security rules (Effect Events, `postMessage` origin, parallel fetches, storage `try/catch`); the "Core refs" auto-load is gone; curated `export *` barrels stay allowed
- `standards/react/refs/*.md` (7): Changed — trimmed to what tools cannot check; DOMPurify hardening
- `standards/nextjs/SKILL.md`: Changed — v1.6.0 format; Server Actions are public endpoints, the proxy is not authorization, no user data in shared caches
  - Fixed — patch floor is now 16.5.2 (or 15.5.31); Docker base `node:26-alpine`; `'use cache: remote'` survives redeploys from 16.5; App Router errors use `catchError` (16.3); `recommended-latest` hooks preset removed
- `standards/nextjs/refs/rendering-and-caching.md`: Changed — the only revalidation table
- `standards/nextjs/refs/*.md` (6 others): Changed — trimmed; Pages Router is a short stub; narrower route globs
- `standards/nextjs/refs/architecture.md`, `data-fetching.md`, `i18n.md`, `server-actions.md`, `server-components.md`, `state-management.md`: Removed — merged
- `standards/react/_INDEX.md`, `standards/nextjs/_INDEX.md`, `install.sh`: Changed — routes and file list

### [10] — Dart and Flutter rules shrink by 73% and stop teaching two bugs

Agents writing Dart or Flutter now read about 7,150 tokens of rules instead of 26,900. The old rules taught two bugs: putting a secret key in `--dart-define`, and a token-refresh interceptor that freezes the app. Both are corrected. Error handling now uses a sealed `Result` type instead of the abandoned `dartz` package, project-specific house style is generalized, and the most common agent failure (deprecated APIs) gets a table with `dart fix` notes. On a new hidden-bug test the rewrite finds as many planted bugs as today's rules with a payload 62% smaller, and without the eight house-style complaints per review.

Spec: v1.6.0-plan Phase 2.6 (workspace/update/v1.6.0-plan.md)

- `standards/flutter/SKILL.md`: Changed — v1.6.0 format; absorbs design-system, error-handling, security and isolate rules; adds `mounted` after `await`, `ListView` in `Column`, deprecated-API table, golden tests, background push handler
  - Fixed — `--dart-define` and bundled `.env` values are not secret; `spacing` arrived in Flutter 3.27; `dio_certificate_pinning` does not exist (pin SPKI in `validateCertificate`); Flutter 3.50 `material_ui` migration
- `standards/flutter/refs/networking.md`: Changed — correct token refresh (separate `Dio`, retry flag, `reject` on failure); no-op request "security headers" removed
- `standards/flutter/refs/*.md` (other 7): Changed — trimmed; CI samples and extra routers and state libraries cut to a few lines; mocktail and `MockBloc` facts fixed
- `standards/flutter/refs/concurrency.md`, `dependency-injection.md`, `design-system.md`, `error-handling.md`, `security.md`: Removed — merged
- `standards/dart/SKILL.md`, `refs/testing.md`, `refs/tooling.md`: Changed — v1.6.0 format; tooling is the lint kit (lints 6.1, flutter_lints 6.0, `prefer_const_*` on, analyzer `plugins:`, DCM removed); Dart 3.13 parameter and `new` changes; tall formatter from 3.7
- `standards/dart/_INDEX.md`, `standards/flutter/_INDEX.md`, `install.sh`: Changed — routes and file list

### [9] — CSS and GraphQL rules shrink by 63%, CSS gains accessibility basics, and nine GraphQL facts are fixed

Agents styling interfaces or building GraphQL APIs now read about 9,600 tokens of rules instead of 25,700. CSS has Critical rules for the first time: visible focus, never blocking zoom, contrast and not colour alone, motion gated per animation, untrusted input kept out of CSS, and no string-built Tailwind classes. GraphQL gives authorization, batching, breaking changes and introspection one home each, and fixes a backwards nullability rule and a plugin that does not exist. On a new hidden-bug test the rewrite finds as many planted bugs as today's rules with a payload half the size.

Spec: v1.6.0-plan Phase 2.4 (workspace/update/v1.6.0-plan.md)

- `standards/css/SKILL.md`: Changed — v1.6.0 format with Critical accessibility and security rules
  - Fixed — reduced motion is gated per animation (the blanket `0.01ms` reset is gone); `dvh` is not a performance risk; Baseline tiers per web-features 3.50 (`light-dark()`, `text-wrap: balance` now Widely)
- `standards/css/refs/*.md` (8): Changed — trimmed; Tailwind 4.3 facts; Stylelint 16+ has no stylistic rules; obscurity-based "security" rules removed
- `standards/graphql/SKILL.md`: Changed — v1.6.0 format; one home each for authorization, DataLoader, breaking changes, introspection
  - Fixed — making an output field non-null is safe (the breaking direction is non-null to nullable); `ApolloServerPluginPersistedQueryManifest` does not exist (safelists live in GraphOS Router or Yoga); automatic persisted queries are not a security control; `loadMany` batches; raw IDs need per-lookup authorization, not encoding; `require-id-when-available` is now `require-selections`; GraphQL Armor replaces the dead limit packages
- `standards/graphql/refs/schema-design.md`, `security.md`, `tooling.md`: Changed — trimmed
- `standards/graphql/refs/conventions.md`, `performance.md`, `testing.md`: Removed — merged into the files above
- `standards/css/_INDEX.md`, `standards/graphql/_INDEX.md`, `install.sh`: Changed — narrower GraphQL file globs; routes and file list

### [8] — Swift rules shrink by 55%, and three rules that never loaded now do

Agents writing Swift now read about 4,800 tokens of rules instead of 10,700. The first Critical rule is that `@unchecked Sendable` needs a lock and a comment. Rules on cancellation, blocking work and retain cycles moved into the main file, because the files they lived in never loaded automatically. Eight facts are corrected. On a new hidden-bug test, the rewrite finds as many planted bugs as today's rules (11.5 of 12 on average, against 11) with fewer false alarms.

Spec: v1.6.0-plan Phase 2.5 (workspace/update/v1.6.0-plan.md)

- `standards/swift/SKILL.md`: Changed — v1.6.0 format: Tools first, Critical (`@unchecked Sendable` first), Major; absorbs the kept rules of three deleted refs
- `standards/swift/refs/tooling.md`: Changed — now the tool kit description: `.swiftlint.yml` with custom rules (`@unchecked Sendable`, `print`, `os_unfair_lock`), per-group warnings-as-errors via `.treatWarning` (SE-0480, tools 6.2) and `SWIFT_WARNINGS_AS_ERRORS_GROUPS`, Thread Sanitizer, Outskirts
  - Fixed — Periphery is archived (fork: Outskirts); `trailing_comma` is on by default; `unused_import` is an analyzer rule
- `standards/swift/refs/concurrency.md`, `interop.md`, `testing.md`: Changed — trimmed to depth the main file lacks
  - Fixed — `InferIsolatedConformances` is implied by MainActor-default isolation; exit tests do not run on iOS, tvOS, watchOS or visionOS
- `standards/swift/refs/language-conventions.md`, `memory-management.md`, `performance.md`: Removed — kept rules moved into `SKILL.md`
- `standards/swift/_INDEX.md`, `install.sh`: Changed — routes and file list
- Follow-up: FLAG-LIST.md and ARCHITECTURE.md refreshed in the v1.6.0 docs pass

### [7] — Database rules shrink by 45%, with nine wrong facts fixed

Agents working on PostgreSQL or Redis now read about 3,200 tokens of rules instead of 5,800. The real traps stay: unsafe ORM sync, locking migrations, connection-pooler state, and app roles that skip row-level security. Textbook and operations material is gone, and nine facts are corrected against the PostgreSQL docs. The Supabase hidden-bug test still finds all 12 planted bugs with a 35% smaller payload.

Spec: v1.6.0-plan Phase 2.1 (workspace/update/v1.6.0-plan.md)

- `standards/database/SKILL.md`: Changed — v1.6.0 format: Critical (migrations, connections and roles), Major (schema, queries and transactions, Redis and Valkey); targets PostgreSQL 15+ (current 19)
- `standards/database/refs/migrations.md`: Added — safe live-table migrations and the expand-contract recipe
- `standards/database/refs/postgresql.md`: Added — pooling detail, RLS outside Supabase (`security_invoker` views, `FORCE ROW LEVEL SECURITY`), hardening, SQL traps, PostgreSQL 17–19 features
  - Fixed — `DETACH PARTITION` locks the parent (use `CONCURRENTLY`); a `lower()` index does not serve `ILIKE`; the real `UPDATE … FROM` trap is a self-join; GIN serves `@>`, not `->>`; Prisma `pgbouncer=true` scoped to PgBouncer < 1.21 and port 6543
- `standards/database/refs/postgresql-*.md` (4), `redis-*.md` (2), `sql-gotchas.md`: Removed — merged into the files above
- `standards/database/_INDEX.md`, `install.sh`: Changed — routes and file list
- Follow-up: `FLAG-LIST.md` and `ARCHITECTURE.md` still list the old refs; refreshed in the v1.6.0 docs pass

### [6] — Supabase rules are half the size, with three wrong facts fixed and two security gaps closed

Agents working on Supabase now read about 5,900 tokens of rules instead of 10,700. Each rule appears once, Critical rules come first, and agents are told to run Supabase's own security checker before anything else. Three wrong facts are fixed, two missing security rules are added, and nothing was removed without approval.

Spec: v1.6.0-plan Phase 2.1 (workspace/update/v1.6.0-plan.md)

- `standards/supabase/SKILL.md`: Changed — rewritten in the v1.6.0 format: "Tools first" (`supabase db advisors`, `db lint`), then Critical (grants and RLS, keys and admin access, database functions) and Major (policies, clients and Edge Functions, workflow); anti-pattern list and per-rule "Signal" lines removed
  - Fixed — `WITH CHECK` reason (an UPDATE with no `WITH CHECK` reuses `USING`; the real bug is `with check (true)`); Realtime `DELETE` events are not filtered by RLS
  - Added — views need `security_invoker = true`; `SECURITY DEFINER` functions need `revoke execute … from public, anon, authenticated`
- `standards/supabase/refs/rls.md`: Changed — one canonical table migration, views, the recursion-safe role helper (moved from `database-functions.md`), grant details, restrictive policies
- `standards/supabase/refs/edge-functions.md`, `keys-and-clients.md`, `migrations.md`: Changed — keep only what the main file lacks (auth-mode table, `SUPABASE_SECRET_KEYS` shape, key table, two-client example, CLI v3 commands, storage example); removed the v2-only `--linked --yes` advice
- `standards/supabase/refs/tooling.md`: Added — the check commands, what each advisor lint covers, and a pgTAP test for policies missing `to`
- `standards/supabase/refs/checklist.md`, `refs/database-functions.md`: Removed — duplicates of the main file (the checklist had no route)
- `standards/supabase/_INDEX.md`, `vocab/tag-vocabulary.json`: Changed — routes for the new tooling ref and view/definer keywords
- `install.sh`: Changed — regenerated file list

### [5] — Every rule file now says when it was last checked

The Dart, Flutter and GraphQL rule files now carry the same review dates as the rest of cook, so the freshness check passes again and clearly shows these three libraries as out of date. This is the groundwork step of the v1.6.0 compression release; no rule changed.

Spec: v1.6.0-plan Phase 0 (workspace/update/v1.6.0-plan.md)

- `standards/dart/SKILL.md`, `standards/flutter/SKILL.md`, `standards/graphql/SKILL.md`: Added — `metadata.targets` (marked stale, with the v1.6.0 phase that rewrites it) and `metadata.last_reviewed` (date of the file's last git change, not a new review)
- `standards/dart/refs/*.md` (2), `standards/flutter/refs/*.md` (13), `standards/graphql/refs/*.md` (6): Added — frontmatter with `last_reviewed` set to each file's last git change date
- Follow-up: `scripts/check_freshness.py` now passes and warns on 24 stale files; the v1.6.0 Phase 2 rewrites bump these dates

## 2026-12-15

### [4] — Web rules stop teaching outdated Next.js, CSS, TypeScript and Node.js defaults

Code written with cook's web rules now starts new Next.js apps on the recommended caching model, treats CSS features by how widely browsers support them today, targets Node.js 26 and TypeScript 7, and matches the web stack's settings instead of contradicting them. The React login example now follows its own folder's rules. Every date and version was checked against primary sources first.

Spec: v1.5.0-plan Step 2 (workspace/update/v1.5.0-plan.md)

- `standards/nextjs/SKILL.md`: Changed — Cache Model Decision: new projects set `cacheComponents: true` + `partialPrefetching: true` (top level); existing legacy apps migrate as a separate change; Next.js 17 always-on is announced only; Node.js 26 LTS target
- `standards/nextjs/refs/tooling.md`: Changed — Node.js 26 LTS in CI, Docker and production (24 in maintenance to 2028-04-30); Upgrade Protocol step 5 schedules the Cache Components move instead of skipping it
- `standards/nextjs/refs/testing.md`: Changed — Node 26 LTS for Vitest 5
- `standards/react/refs/security.md`: Fixed — `AuthProvider` example uses `<AuthCtx value>`, no manual `useMemo`/`useCallback`, an `AbortController` with cleanup, and a CSRF header on logout; prefer server-read user where the framework allows
- `standards/css/SKILL.md`: Changed — Baseline tiers per web-features 3.50
  - Widely: `light-dark()`, `color-mix()`, `oklch()`, `text-wrap: balance`, `svh`/`lvh`/`dvh`
  - Newly, with a harmless fallback: view transitions (same- and cross-document), anchor positioning, scroll-driven animations, `@scope`, `@property`, relative colour (Widely dates listed)
  - `@scope` is progressive enhancement only
- `standards/css/refs/layout.md`: Changed — Baseline section with dates; anchor positioning, cross-document view transitions and scroll-driven animations move from Limited to Newly; what a harmless fallback means
- `standards/css/refs/theming.md`: Changed — no guard on Widely features; relative colour gets a `color-mix()` base value plus `@supports` upgrade (a duplicate custom-property declaration is not a fallback); `@property` labelled Newly; new anti-pattern
- `standards/css/refs/architecture.md`: Changed — `@scope` labelled Newly (Widely 2028-09-24), never the only scoping mechanism
- `standards/nodejs/SKILL.md`: Changed — Node.js 26 Active LTS target; Node 24 maintenance until 2028-04-30; future-tense sentence removed
- `standards/typescript/SKILL.md`: Changed — target TypeScript 7.0 with the 6.x API alias for tools; Node.js 26 LTS
- `standards/typescript/refs/tooling.md`: Changed — match `stacks/web`
  - Node example drops the `es2024` `target`/`lib` pin (TS 7 default tracks the latest stable ES, es2025 today)
  - bundled apps use `module: preserve`
  - `no-unused-vars` and `no-fallthrough` off; `tsc` owns them
  - no `vitest/globals` types; tests import from `vitest`
  - Vitest 5 `clearMocks` default; set `restoreMocks` and `unstubGlobals`
  - TS 7 pinned `~7.0.2`, TS 6 alias `^6.0.2`
- `standards/typescript/refs/testing.md`: Changed — no manual mock reset on Vitest 5; calls recorded in `beforeAll` or setup files are wiped; new anti-pattern
- Follow-up: merge Step 1 (`fix/standards-web-security`) first; this branch is built on it

## 2026-12-14

### [3] — Commits follow the kermit v4 style

Every commit in this repo now follows the kermit v4 commit style. The old kermit v3 settings, which v4 no longer reads, are gone.

- `CLAUDE.md`: Added. It holds the kermit commit rule.

### [2] — Next.js and React rules check for unpatched framework versions and stop a cross-tenant cache leak

Code reviewed or written with cook's Next.js and React rules now starts by checking that the installed framework versions are above the current security patch level, and reports an unpatched version before anything else. The caching rules no longer call migration optional: they forbid the one caching pattern that could show one customer's data to another. Every version number and advisory was checked against Next.js and React primary sources first.

Spec: v1.5.0-plan Step 1 (v1.5.0-plan.md)

- `standards/nextjs/SKILL.md`: Security — new P0 "Security Patch Floor" section; `targets` 16.5 current; `last_reviewed` 2026-12-14
  - read `next` / `react` / `react-dom` from the lockfile first; below the floor is a defect to report first
  - floor at review: `next` 16.5.0+, 16.4.5+ (16.4 line), 15.5.29+ (15 line); names the announced 2026-12-15 release on 16.5.x as the next floor
  - sources: Next.js blog, React blog, GitHub advisories; `npm audit` / Dependabot track the live floor
  - P1 caching rule and anti-patterns: no `unstable_cache()` around a `'use cache'` function; identity as plain string arguments
- `standards/nextjs/refs/rendering-and-caching.md`: Security — replace "`unstable_cache` keeps working; migrating is optional"
  - never call a `'use cache'` function through `unstable_cache()` (GHSA-mfr8-8qww-v76h, 16.3.0–16.4.4)
  - user, tenant and locale identity as plain string arguments; binary-argument key collision (GHSA-rhh4-g77r-r9qj)
  - draft mode: no `enable()` / `disable()` inside cached functions; branch on `isEnabled` outside the cached scope
  - `unstable_cache` is not deprecated; migrate a function whole, never by wrapping
- `standards/nextjs/refs/security.md`: Security — tenant ID in cache keys; no-wrap rule; new "Framework Patch Level" section; two anti-patterns
- `standards/nextjs/refs/tooling.md`: Upgrade Protocol step 1 compares lockfile versions with the patch floor; CI runs `npm audit` and Dependabot or Renovate security updates
- `standards/react/SKILL.md`: Security — P0 patch floor: `react` / `react-dom` / `react-server-dom-*` at 19.3.1, 19.2.9, 19.1.10 or 19.0.9 (GHSA-xqc2-xf4c-x3h3, 2026-10-14)
- `standards/nextjs/_INDEX.md`, `vocab/tag-vocabulary.json`: route `use cache`, `unstable_cache`, `cacheLife`, `cacheTag`
- Follow-up: when the 2026-12-15 Next.js security release ships, raise the 16.x floor in `standards/nextjs/SKILL.md`, then merge to `main` and re-run `install.sh`

### [1] — Supabase rules stop teaching tables that signed-out users can reach

Code written with cook's Supabase rules now grants table access explicitly, limits every access rule to the right users, checks callers properly in server functions, uses the new API keys, and pushes database changes to the live project only on purpose. Each fix was checked against Supabase's own docs first.

Spec: v1.4.0-plan Phase 1 (v1.4.0-plan.md)

- `standards/supabase/SKILL.md`: Security — new P0 rules and `targets` / `last_reviewed` frontmatter
  - per-role `grant` in the migration that creates a `public` table (no automatic grants since 2026-10-30); never fix `42501` with `grant all`
  - every policy names its role with `to`; `as restrictive` for must-hold checks such as MFA `aal2`
  - no new legacy `anon` / `service_role` keys (retiring early 2027)
  - Edge Functions: `withSupabase({ auth })` with matching `verify_jwt`; admin queries filter by `ctx.userClaims.id`; `getClaims()` over `getUser()`; constant-time key compares
  - CLI v3: `db push` targets local, so hosted pushes use `--yes --remote`
  - triggers add `supabase/config.jsonc` and `supabase/schemas/**`
- `standards/supabase/refs/rls.md`: grant + enable + policy migration example; `to` on every policy; restrictive-policy section; sequence grants; the `alter default privileges` trap
- `standards/supabase/refs/edge-functions.md`: rewritten around `withSupabase` auth modes; admin-client scoping; `getClaims` vs `getUser`; constant-time compare with `jsr:@std/crypto/timing-safe-equal` replaces an `!==` key check
- `standards/supabase/refs/keys-and-clients.md`: legacy key retirement; browser refusal of secret keys is not a safeguard; current env var names
- `standards/supabase/refs/migrations.md`: CLI v3 `--remote` / `--yes`, flags removed in v4, declarative schemas, `config.jsonc`
- `standards/supabase/refs/database-functions.md`, `standards/supabase/refs/checklist.md`: policies name their role; checklist covers grants, keys, Edge Function auth and CLI v3
- `standards/supabase/_INDEX.md`, `vocab/tag-vocabulary.json`: route `withSupabase`, `@supabase/server`, `getClaims`, `supabase db push`, `declarative schema`, `config.jsonc` and `supabase/schemas/**` to the shelf
- Checks: `check_freshness.py` no longer flags the supabase shelf; `check_index_routes.py` and `check-vocab-parity.py` pass; rule inventory shows no lost P0 rule
- Follow-up: re-run `install.sh` so the installed `/cook` picks up the fixes

---

## [stacks-web-v0.1.1] — 2026-12-14 · Web stack: hold TypeScript at 7.0 until 7.1 is tested

**fix(stacks): pin `@typescript/native` to `~7.0.2` so TypeScript 7.1 does not install untested on its release day.**

- `stacks/web/stack.json`: `@typescript/native` `^7.0.2` → `~7.0.2`. `version` 0.1.1, `last_reviewed` 2026-12-14. On 2026-12-14 npm `latest` is 7.0.2 and 7.1 is at `7.1.1-rc`.
- `SKILL.md` rule 1: the reason for the TypeScript 6 alias is now "typescript-eslint 8 needs the TypeScript 6 API (peer range below 6.1)", not "TypeScript 7 has no compiler API", which 7.1 no longer holds.
- `MIGRATION.md`: the pin and its exit condition (TypeScript 7.1 moves in with stack 0.2.0, plan decision D6). The S1 bucket row reworded to match.
- `tsconfig.json`, `eslint.config.js`, `vitest.config.ts`: header now names `cook web stack 0.1.1`.
- `node stacks/web/test.mjs`: PASS (good fixtures pass; 45/45 bad fixtures fail with the expected diagnostic only).
- Heph: no field changes. The version bump is relayed to the Heph session.

---

## [stacks-web-v0.1.0] — 2026-12-12 · Web stack: config-first standards for TypeScript, React, Vite and Vitest

**feat(stacks): add `stacks/web/`, a manifest-driven stack that tools enforce.**

- `stacks/web/stack.json`: manifest with files, dev dependencies, test globs and commands. TypeScript 7 `tsc` beside the TS 6 API for typescript-eslint.
- `tsconfig.json`, `eslint.config.js`, `vitest.config.ts`: copied into a project by the installer. Each starts with a `cook web stack 0.1.0` header.
- `SKILL.md`: 25 rules a tool cannot check (version changes and judgment calls). `MIGRATION.md`: the linter decision (ESLint over Biome, 31/31 against 21/31 fixtures) and a bucket for every rule from the TypeScript, React, global-security and CSS-floor shelves.
- `test.mjs` and `fixtures/`: 7 good and 45 bad fixtures. CI runs it on every change under `stacks/` (`.github/workflows/stacks.yml`).
- `.gitignore`: local plans, evals and verify scripts moved to an ignored `workspace/` folder.
- No change to `standards/`, `scripts/`, `vocab/`, `refs/` or `install.sh`.

---

## [v1.2.0] — 2026-10-24 · Subagents read slices of one payload; a React or TypeScript review always sees its core rules

**feat(compile): payload manifest and slice command for per-subagent reads; core concept refs in auto mode.**

- `scripts/cook_compile.py`: new `slice --payload <file> --section <header|rel> [...]` prints only the named sections of a compiled payload, read through its manifest. Output is byte-identical to the section in the payload. No LLM, no recompile. Exit 1 for an unknown or ambiguous section (the list is on stderr), exit 2 for a missing, corrupt or stale manifest. `--list` prints the sections.
- `scripts/cook_run.py`: the envelope gains a top-level `sections` list of `{header, rel, bytes}` beside `manifest_path`. A cache hit carries the same list. New `--consumer <label>`.
- `scripts/cook_telemetry.py`: `record --consumer <label>` stores the label. `--status` gains a "By consumer" breakdown, so reuse and reinjection are visible.
- `refs/payload-reuse.md` (new): the caller contract. Pass the payload path. A subagent runs `slice` for its sections. Inject the full payload only when the caller sets `inject: full`.
- `standards/react/_INDEX.md`, `standards/typescript/_INDEX.md`: new `Core refs (auto mode):` line. react loads `hooks`, `performance`, `security`; typescript loads `global/error-handling`, whenever the domain routes in auto mode. No rule text changed.
- `scripts/cook_route.py`: `skill_list_auto` reads the core line. Explicit flags ignore it. `--explain` names the core line as the reason.
- `scripts/check_index_routes.py`: every name on a `Core refs` line must resolve to a ref file.
- `refs/telemetry.md`, `refs/protocol-cook.md`, `refs/protocol-manual.md`, `ARCHITECTURE.md`, `README.md`: describe `sections`, `slice`, `--consumer` and the core line. `install.sh`: manifest gains `refs/payload-reuse.md`.
- Why: in the Phase 5b blind test, a plain task summary loaded none of the concept refs, so 5 findings (R8, R9, R10, R11, T10) were caught only by generic rules. With the core set all 5 cite their own rule. Strict blind score: 35/36 on the first pass. The one miss (N5, nextjs) was a line attribution, not a missed rule. 36/36 on the rerun of that one reviewer. Both numbers are in `eval-6.md`.
- Effect: 3 slices (global, react, nextjs SKILLs) read 15,359 of 43,571 B (35.3%) on `layout-tsx`. Auto routing only adds files: react auto +15,177 B, typescript and nextjs auto +2,492 B. Size cost: 6 original fixtures go from 252,370 B to 257,354 B, +4,984 B (+2.0%) vs 5b. Total is still 18.4% below Phase 0 (315,536 B), down from 20.0% after 5b. Rule inventory diff: 0 lost.

## [v1.2.0] — 2026-10-24 · Short everyday words no longer load whole shelves; test code inside a normal file still loads the testing rules

**fix(routing): precise vocab aliases; file names no longer trigger shelves.**

- `vocab/tag-vocabulary.json`: 210 loose aliases replaced or removed (85 replaced by specific forms, 125 removed). Examples: `index` to `create index`, `db index`, `btree`; `Layout` to `layout.tsx`, `root layout`; `error` to `error handling`, `try/catch`, `error boundary`; `profile` to `profiling`, `profiler`; `validate` to `input validation`, `validate input`; `package.json` removed. The tag name `database` no longer matches on its own (`match_name: false`). Real signals stay (`.ts`, `tsx`, `sql`, `Package.swift`). Decisions are listed in `improve/perf-v1.2.0/alias-audit.md`.
- `scripts/cook_cache.py`: `classify` matches aliases against prose, extensions, frameworks and whole path segments, never a part of a file name. `index.html` is not `index` and `layout.scss` is not `Layout`. An alias that starts with a dot (`.d.ts`) also matches the end of a file name.
- `standards/{react,nodejs,typescript,css}/_INDEX.md`: file patterns on structural refs only, so a bare `--<domain>` can filter them. react `tooling`: `vite.config.*`, `eslint.config.*`, `.eslintrc*`, `webpack.config.*`, `babel.config.*`, `.babelrc*`. nodejs gains rows for `tooling` (`package.json`, `.nvmrc`, `.node-version`, `.npmrc`, `.env.example`) and `testing` (`*.test.*`, `*.spec.*`, `__tests__`). typescript `testing`: `*.test.*`, `*.spec.*`, `__tests__`. css `tooling`: `.stylelintrc*`, `stylelint.config.*`, `postcss.config.*`, `.browserslistrc`, `lightningcss.config.*`. Concept refs (hooks, security, state, performance, component patterns, async-errors, runtime-safety) stay pattern-free and always load under a bare flag.
- `scripts/cook_route.py`: new `content:<token>` signals in the file-pattern column. `scan_contents()` reads the first 256 KB of each touched source file (ts, tsx, js, jsx, mjs, cjs, mts, cts) once per run; a ref loads when its token is found. Manifests are never scanned. Test code in a normal file (`@testing-library`, `msw`, `vitest`, `jest`, `describe(`, `renderHook`) now loads `react/testing` under a bare `--react`. The cache key gains the hit list only when a hit exists.
- `scripts/cook_route.py`: `--explain` gives the right reason for a ref a bare flag left out. With task text: no file pattern matched and no keyword occurs in the task text. Without task text: no file pattern matched and no keyword was checked. A content signal is named when the ref has one.
- `standards/*/_INDEX.md` keywords: `index`, `explain`, `Layout`, `slices`, `render`, `screen`, `act`, `store`, `profile`, `dialog`, `tabs`, `menu` tightened. `verify/done/check-vocab-parity.py` gains `IN_SHELF_ONLY`: loose words that stay as ref selectors inside an already-routed shelf.
- `standards/database/_INDEX.md`: new row `database -> sql-gotchas ref` with file pattern `**/*.sql` and keywords `timestamptz`, `ilike`, `jsonb`, `pg_trgm` (added as database aliases). The ref had no row before, so it never loaded in auto mode.
- `refs/protocol-manual.md`, `ARCHITECTURE.md`, `FLAG-LIST.md`: describe path-segment matching and content signals.
- Effect on the 6 fixtures: `css-only` 38,807 B to 20,396 B (no database or nextjs file), `node-api` 43,595 B to 29,636 B, `flutter-screen` 56,969 B to 52,023 B, `react-nextjs` 79,996 B to 52,532 B, `supabase-migration` 58,660 B to 60,274 B (gains `sql-gotchas`), `swift-macos` unchanged. Total 315,536 B to 252,370 B (20.0% cut). 4 new true-positive fixtures route as before. Rule inventory diff: 0 lost. Blind eval: 36/36 in auto mode and with bare flags.

## [v1.2.0] — 2026-10-24 · A bare domain flag loads only the refs the touched files match; `--<domain>:all` keeps the full shelf

**feat(routing): bare domain flags match refs from touched files; --<domain>:all keeps the full shelf.**

- `scripts/cook_route.py`: a bare `--<domain>` with no prose and no sub-ref now loads `SKILL.md`, every ref with no file pattern in `_INDEX.md` (always loads), and the refs whose file pattern matches the touched files (`--path`, else git). A patterned ref with no match is skipped. (Option C, 2026-10-24: the first build loaded only SKILL.md for react.) With zero file signals it loads the full shelf, as before. With prose, keyword matches are unioned with the file-pattern matches. `--<domain> --<domain>:<ref>` and `--global` are unchanged. New `refs_by_files()` and `explicit_fallbacks()`; `skill_list_explicit()` takes the touched files.
- New flag `--<domain>:all`: the full shelf (`SKILL.md` + every ref), the old bare behaviour. `all` validates like any sub-ref and no shelf has a ref named `all`.
- `scripts/cook_run.py`: the envelope carries `fallback_reason: "no_file_signals"` when a bare flag fell back to the full shelf. `--explain` names the file pattern and the matching file for each ref a bare flag loads.
- `scripts/cook_cache.py`: explicit-flags fingerprints carry a rule version (`flag_rules: 2`), so entries built under the old full-shelf rule are not served. The key already included the file list. Auto-mode keys are byte-identical.
- `refs/protocol-explicit.md`, `refs/protocol-manual.md`, `FLAG-LIST.md`, `README.md`: describe bare-flag matching, the fallback and `:all`.
- Effect on `react-nextjs` with `--react --nextjs`: 79,996 B (`:all`) to 55,157 B, 69% of the full shelves (31% cut). Auto-mode fixtures: 0 skill lists changed, payloads byte-identical.

## [v1.2.0] — 2026-10-23 · The model reads about 3 KB of protocol per /cook call instead of 6–10 KB

**perf(protocol): move routing steps into cook_run, slim the protocol docs.**

- `SKILL.md`: body cut to the essentials: what cook is, the one command, the `needs_llm` / `platform_ambiguous` branch, the return rule. It points to `refs/protocol-cook.md` only when `/cook` carries args or a telemetry flag. Frontmatter is byte-identical.
- `refs/protocol-cook.md`: 3,673 B to 2,411 B. Keeps Step 0 (telemetry flags), the run command, the `needs_llm` canonicalisation rule and the corrupt-cache note.
- `refs/protocol-explicit.md`: 4,285 B to 1,593 B. Keeps only the flag grammar. The path-list rules moved verbatim to a new "Explicit mode — path list" section of `refs/protocol-manual.md`, because `cook_route.py` already applies them.
- `refs/protocol-manual.md`: gains the moved path-list section; notes `--explain`.
- `scripts/cook_run.py`: new `--args "<raw text after /cook>"` (or `--args -` for stdin). The script splits flags from prose with the grammar the protocol used to teach (`--x` is a flag until a bare `--`), so the model never reads the grammar. Invalid flags fail with the same exit code and message as `--flag`. `--flag` and `--prose` still work and merge.
- `scripts/cook_run.py`: new `--explain` adds an `explain` object to the envelope (`loaded`: why each file loaded; `dropped`: why sibling files did not). No other envelope field and no payload byte changes.
- `scripts/cook_route.py`: new `explain()` and `index_reasons()` give the reasons: route tag with the matched alias, `_INDEX.md` file pattern or keyword, flag, P0.
- `README.md`, `ARCHITECTURE.md`, `FLAG-LIST.md`, `llms.txt`, `refs/telemetry.md`: describe the single call, `--args`, `--explain` and `protocol-manual.md`; step-by-step lookup/classify/write/compile/heal text aimed at the model removed.
- Protocol bytes read per call (SKILL body + protocol-cook): auto 5,958 B and flags 10,243 B before, 3,285 B for both now. Routing parity unchanged (0 fixtures changed); payloads byte-identical.

---

## [v1.2.0] — 2026-10-23 · a /cook run now costs one script call instead of five or six

**perf(scripts): add cook_run.py single-call resolver.**

- `scripts/cook_run.py` (new): one process does lookup, classify, skill derivation, compile with `--manifest`, cache write with `--payload`, and the telemetry record. Auto and explicit-flags runs take 1 call on a miss and on a hit (from 6 and 4). Prose mode is one call too and never writes the cache. A run that needs the model stops with `needs_llm` and `llm_input`; `--resume <fingerprint> --tags <list>` finishes it (2 calls, the only two-call path). Telemetry is best-effort and never changes the exit code or the envelope.
- `scripts/cook_route.py` (new): the skill-list rules (auto routes plus `_INDEX.md` pattern and keyword matches; explicit-flag path list). `verify/routing_parity.py` now imports it, so the gate and the product share one implementation. Routing parity is unchanged (0 fixtures changed).
- `scripts/cook_cache.py`: `cmd_lookup`, `cmd_classify` and `cmd_write` split into callable `do_lookup`, `do_classify`, `do_write` plus thin CLI wrappers. CLI flags and output are unchanged. New `CookError` for user-facing failures.
- `scripts/cook_compile.py`: `compile_to_file()` extracted from `main()`; CLI output unchanged.
- `scripts/cook_telemetry.py`: `record_fire()` extracted from `cmd_record`; CLI unchanged.
- `SKILL.md`, `refs/protocol-cook.md`: Steps 1–6 replaced by "run `cook_run.py`, branch on `needs_llm`, return the envelope". Protocol text read per auto call: 11,103 B to 5,958 B.
- `refs/protocol-manual.md` (new): the previous step-by-step text, kept for Codex and humans.
- `refs/protocol-explicit.md`: flags go to `cook_run.py --flag`; flag grammar and path-list rules kept. Explicit call: 15,542 B to 10,243 B.
- `refs/telemetry.md`: notes that `cook_run.py` records the fire itself.
- `install.sh`: manifest now ships `cook_run.py`, `cook_route.py` and `protocol-manual.md`.

---

## [v1.2.0] — 2026-10-23 · A repeat /cook run returns the finished standards payload without recompiling

**perf(cache): reuse the compiled payload on a cache hit.**

- `scripts/cook_cache.py`: `write --payload <file>` stores `payload_path`, `payload_sha256`, `payload_bytes`, `payload_sections`, per-skill `source_checksums` and a `compiler_checksum`. `lookup` returns `status: "hit"` with `compile_needed: false` and a `payload` object when every checksum still matches. A missing payload file, an edited source standard, a changed compiler, a different `--budget` or a payload path outside `.agent-skills/` returns `stale` with a `stale_reason`. Entries written before this change stay valid and return `compile_needed: true`. The fingerprint basis is unchanged.
- `scripts/cook_compile.py`: `--manifest [PATH]` writes `payload-<fp>.json` beside the payload, one `{header, rel, bucket, byte_start, byte_end}` row per section. The envelope gains `manifest_path` and keeps all existing fields.
- `refs/protocol-cook.md`, `refs/protocol-explicit.md`: on `compile_needed: false`, skip compile and `heal` and return the stored envelope. On a miss, compile first, then `write --payload`.
- `ARCHITECTURE.md`: cache-hit line notes the skipped compile and the stale triggers.
- Round trips on the `node-api` hit path: 4 → 2 (lookup, optional telemetry record). Miss path unchanged at 6.

---

## [v1.1.0] — 2026-10-23 · Next.js standards match Next.js 16.4 and stop repeating React rules

**perf(standards): refresh and condense the nextjs shelf.**

- Scope: 14 files, 14,917 → 11,731 tokens (−21%); every ref stamped `last_reviewed: 2026-10-23`. `refs/security.md` was finished in the security merge. The 2026-10-18 edits were reviewed against nextjs.org and kept, with fixes on top.
- `standards/nextjs/SKILL.md`: Node 24 LTS recommended (Next's own minimum is 20.9, which is end of life); export rule allows the default exports Next.js file conventions require (`route.ts` and `proxy.ts` use named exports); generic React rules replaced by pointers to `standards/react/`.
- `standards/nextjs/refs/app-router.md`: `proxy.ts` (Node-only), `forbidden()`/`unauthorized()` still behind `experimental.authInterrupts`, `after()` stable with request APIs read before the callback.
- `standards/nextjs/refs/rendering-and-caching.md`, `data-fetching.md`, `server-components.md`, `server-actions.md`: Cache Components, `updateTag` vs `revalidateTag(tag, 'max')`, `connection()` inside `<Suspense>` for `new Date()`/`Math.random()` during prerender; walkthroughs reduced to rules; Server Action security points to `refs/security.md`.
- `standards/nextjs/refs/architecture.md`: Feature-Sliced Design reduced to decision rules; `next analyze` (16.1+); Edge runtime deprecated, Cache Components needs Node.
- `standards/nextjs/refs/styling-and-optimization.md`: Next.js 16 image defaults (`qualities: [75]`, 4-hour `minimumCacheTTL`, `remotePatterns` over `domains`, `preload` over `priority`).
- `standards/nextjs/refs/testing.md`: Playwright for async Server Components; MSW 3; generic React testing points to `standards/react/refs/testing.md`.
- `standards/nextjs/refs/i18n.md`: `next/root-params` stable from 16.3; on 16.0–16.2 it needs `experimental.rootParams`; next-intl 4 in `proxy.ts`.
- `standards/nextjs/refs/pages-router.md`: legacy detail cut by 47%.
- `standards/nextjs/_INDEX.md`, `vocab/tag-vocabulary.json`: keywords `proxy.ts`, `forbidden()`, `unauthorized()`, `after()` (specific forms, so a task that says "after" does not load Next.js).

---

## [v1.1.0] — 2026-10-23 · React standards match React 19.3 and the React Compiler, at 39% fewer tokens

**perf(standards): refresh and condense the react shelf.**

- Scope: 8 files, 10,695 → 6,520 tokens (−39%); every ref stamped `last_reviewed: 2026-10-23`. `refs/security.md` was finished in the security merge.
- `standards/react/SKILL.md`: targets React 19.3; `useEffectEvent` (stable since 19.2) call-site limits; restated anti-patterns removed; the 2026-10-18 edits reviewed and kept, with the accessible-dialog and Compiler-first wording restored.
- `standards/react/refs/hooks.md`: generic recipes (`useDebounce`, `useLocalStorage`, `useOnClickOutside`, `useInView`, `useWindowSize`) replaced by the rules they existed for — SSR-safe storage, cleanup, stable callbacks via `useEffectEvent`.
- `standards/react/refs/tooling.md`: Vite 8 with `@vitejs/plugin-react` 6 (Rolldown) and the Compiler preset; `eslint-plugin-react-hooks` 7 flat configs and Compiler rules.
- `standards/react/refs/performance.md`: memoization guidance follows React Compiler 1.0 — rely on the compiler in new code, keep existing `useMemo`/`useCallback`; Next-specific RSC notes left to the nextjs shelf.
- `standards/react/refs/component-patterns.md`: decision rules only; React 19 `ref` as a prop and `<Context value>`.
- `standards/react/refs/state-management.md`: Zustand 5 `useShallow`, TanStack Query 5 (no `cacheTime`, no query `onSuccess`, throw on `!res.ok`), Redux Toolkit 2.
- `standards/react/refs/testing.md`: MSW 3 (`onUnhandledFrame`, ESM-only, Node 22+, advance fake timers yourself), Vitest 5, Testing Library 16, `vitest-axe`.
- `standards/react/_INDEX.md`: `usePrevious` keyword.
- `CHANGELOG.md`: the condensation entry now says `verify/rule_inventory.py` is a local tool.

---

## [v1.1.0] — 2026-10-23 · Every security rule now ships with cook, in one place per topic, and encryption work gets its own standard

**feat(standards): fold the local security library into shipped shelves and add a `crypto` concern.**

- `standards/security/` (local-only, 94 files, never installed): every source file triaged — 52 merged, 12 already covered, 26 dropped (Django, SAML, LDAP, Kubernetes, C, process docs), 2 deferred (GraphQL, Android/Flutter mobile). Shelf deleted; backup kept locally.
- `standards/global/refs/crypto.md`: new 9th concern — AEAD choices and nonce limits, CSPRNG, envelope encryption and key rotation, TLS (incl. `X25519MLKEM768`, RFC 10024), certificate verification. Password hashing stays in `auth.md`.
- `standards/global/refs/security.md`: injection and deserialization, XSS output encoding, CSP/HSTS/COOP/CORP, SSRF with IMDSv2, uploads, redirects, MCP transport and auth, more LLM/agent output rules, secret scanning.
- `standards/global/refs/auth.md`: password-hash parameter floors, mass assignment, a Session Lifecycle section, transaction-approval binding, NIST SP 800-63B-4 MFA wording; owns CSRF and `__Host-` cookies.
- `standards/global/refs/cicd.md`: package release-age cooldowns (npm `min-release-age`, pnpm `minimumReleaseAge`, Yarn `npmMinimalAgeGate`), install scripts off, trusted publishing, container hardening.
- `standards/global/refs/error-handling.md`, `standards/nodejs/refs/runtime-safety.md`, `standards/database/refs/postgresql-best-practices.md`, `standards/ios/refs/privacy-and-permissions.md`, `standards/css/refs/security.md`: platform-specific security rules (log injection, PID 1 signals, `--disable-proto`, `sslmode=verify-full`, `NSPinnedDomains` CA-key pinning).
- `standards/typescript/refs/security.md`, `standards/react/refs/security.md`, `standards/nextjs/refs/security.md`: generic rules removed in favour of the global owners (−18% across the three). Next.js file reviewed against Next.js 16 docs: `proxy.ts` codemod, Server Action origin checks and `allowedOrigins` format, taint caveats, nonce CSP vs Partial Prerendering, `use cache` per-user keys. TypeScript `can()` no longer throws on `__proto__`/`constructor` roles.
- Review: two security reviewers checked every merged rule against OWASP, NIST, IETF and vendor docs; 18 factual errors fixed (e.g. MCP does not require mTLS; iOS pins CA keys, not leaves; Trusted Types is Baseline), 0 rules removed as unsafe.
- `vocab/tag-vocabulary.json`: new `crypto` tag (29 aliases; password-hashing words stay on `auth`).
- `refs/protocol-cook.md`, `refs/protocol-explicit.md`, `standards/global/_INDEX.md`, `standards/global/SKILL.md`, `FLAG-LIST.md`, `README.md`, `ARCHITECTURE.md`: concern count 8 → 9, `--crypto` flag; security-shelf references removed.
- `.gitignore`, `scripts/check_freshness.py`, `scripts/gen_install_files.py`, `install.sh`: security-shelf references removed; manifest ships `crypto.md`.

---

## [v1.1.0] — 2026-10-23 · Standards payloads get about a quarter smaller on 8 shelves, with no hard rule lost

**perf(standards): condense low-risk refs and SKILL files on 8 shelves.**

- Scope: 17 files, 23,288 → 16,929 tokens (−27%). The 7 low-risk refs shrink 40%. The 8 SKILL files shrink 25% and are now all ≤ 1,400 tokens. `standards/global/SKILL.md` shrinks 3% because nearly all of it is P0.
- Shelves: typescript, nodejs, global, swift, macos, ios, css, database.
- `standards/nodejs/SKILL.md`: detail on built-ins (`node:` prefix), env files (`--env-file`), the permission model, ESM/CJS (`require(esm)`) and structured logging moved to `standards/nodejs/refs/tooling.md`. The "Node.js owns runtime failure modes only" ownership line is restored in tightened form.
- `standards/swift/SKILL.md`: Codable detail moved to `standards/swift/refs/language-conventions.md`. The "Swift owns language-level correctness only" ownership line is restored in tightened form.
- `standards/css/SKILL.md`: the Baseline newer-features section moved to `standards/css/refs/layout.md`.
- `standards/nodejs/_INDEX.md`: tooling ref row gains keywords `node:fs`, `--env-file`, `permission model`, `require(esm)`, `pino`, `winston`, so moved text stays findable.
- `standards/css/_INDEX.md`: layout ref row gains keywords `@supports` and `css baseline`.
- `vocab/tag-vocabulary.json`: new aliases on `nodejs` (`node:fs`, `--env-file`, `permission model`, `require(esm)`) and `css` (`@supports`, `css baseline`). Bare `baseline`, `ESM` and `logging` are not added because they would route unrelated work.
- `verify/rule_inventory.py` (local dev tool; `verify/` is gitignored, so it does not ship): new guard rail. It snapshots every hard rule (never/must/always/…) per file and diffs before and after. It fails on any lost P0 rule or on a version string gone from a SKILL.md. Phase 1 result: 0 lost P0 rules, 0 lost SKILL versions. Non-P0 removals were reviewed and approved.

---

## [v1.1.0] — 2026-10-23 · iPhone and iPad apps get their own standards, and SwiftUI work stops loading Mac rules

**feat(standards): add the ios shelf and route shared Apple vocabulary by platform.**

- `standards/ios/`: new domain shelf. Targets iOS/iPadOS 18+ built with Xcode 27 / iOS 27 SDK. P0 covers the three iOS 27 SDK breakers (UIScene lifecycle mandatory, launch screen mandatory, `UIDesignRequiresCompatibility` ignored), lifecycle and navigation, iPad and iPhone Duo adaptivity, accessibility, background work, privacy, account deletion and CI signing. Six refs: app-lifecycle-and-navigation, ui-and-accessibility, background-and-notifications, privacy-and-permissions, distribution, testing. Platform-neutral SwiftUI state and localization stay on the macOS shelf and are linked, not copied.
- `vocab/tag-vocabulary.json`: new `ios` tag (49 iOS-only aliases). New `apple-shared` tag takes the 24 aliases that are valid on both platforms (SwiftUI, SwiftData, Keychain, entitlement, …) out of `macos`, plus privacy manifest, App Store Connect and TestFlight. `macos` keeps 34 Mac-only aliases.
- `scripts/cook_cache.py`: a native Xcode project (no `package.json` or `pubspec.yaml`) declares its platform from `SDKROOT`/`SUPPORTED_PLATFORMS`. `classify` narrows `apple-shared` to that platform; with no platform signal it routes nowhere and returns `platform_ambiguous: true`. `Info.plist`, `.entitlements` and `PrivacyInfo.xcprivacy` route by folder first, so a Flutter or React Native `ios/Info.plist` now loads iOS rules instead of macOS rules.
- `refs/protocol-cook.md`: Step 2 says how to resolve `platform_ambiguous`.
- `standards/macos/SKILL.md`: scope line points iOS work at the new shelf.
- `README.md`, `ARCHITECTURE.md`, `FLAG-LIST.md`, `SKILL.md`: document the 13th domain and its `--ios` (+ sub-ref) flags. `FLAG-LIST.md` also gains the missing `--macos:hig-conventions` row.
- `install.sh`: manifest regenerated to ship the ios shelf.

---

## [v1.1.0] — 2026-10-18 · Seven standards shelves catch up with the October 2026 toolchain, and stale rules now show up on their own

**fix(standards): refresh typescript, nodejs, css, global, swift, macos and database to current versions.**

- `standards/typescript/`: targets TypeScript 6.x (7.x-compatible). The tsconfig template moves to `nodenext`/`bundler` with `"types": ["node"]`, `verbatimModuleSyntax` and `erasableSyntaxOnly`. ESLint uses `defineConfig` with type-aware `strictTypeChecked`. CI reads Node from `.nvmrc` instead of pinning end-of-life Node 20. The `enum` contradiction, the `JWT_SECRET!` assertion and the Zod 3 APIs are gone. `_INDEX.md` now routes to its refs — before, none were reachable.
- `standards/nodejs/`: targets Node 24 LTS. New rules for native type stripping, `--env-file`, the permission model, `node:` imports and `require(esm)`. Corepack advice reflects that Node 25+ no longer bundles it. Express hardening moved here from typescript.
- `standards/css/`: targets Baseline Widely Available plus Tailwind v4. A Baseline-status table covers anchor positioning, popover, view transitions and `:has()`. The Tailwind ref no longer loads on every `.tsx` edit. v4 `!` syntax fixed; the dead link into the unshipped security shelf removed.
- `standards/global/`: the always-loaded `SKILL.md` drops from 101 to 73 lines (unused trigger block and repeated anti-patterns removed). It adds fail-closed, structured logging, LLM-output-is-untrusted and accessibility rules, and splits token storage into web vs native. `refs/security.md` moves to OWASP Top 10 2025 and adds the missing API7 SSRF row. `refs/auth.md` renumbers OWASP IDs and follows NIST SP 800-63B-4 password rules.
- `standards/swift/`: targets Swift 6.2+ (6.4 notes). Six P0 concurrency rules are now inline. `os_unfair_lock` replaced by `Mutex`/`OSAllocatedUnfairLock`; one shared GCD/Combine exception list; the custom `Clock` that shadowed the stdlib renamed `DateProvider`.
- `standards/macos/`: targets macOS 26+ built with Xcode 27. Intel/Rosetta facts are current, the TCC grant-path contradiction is resolved, deprecated `activate(ignoringOtherApps:)`, calendar keys and `DYLD_PRINT_STATISTICS` are fixed, and the HIG ref gains Liquid Glass, toolbar, sidebar and `Table`.
- `standards/database/`: the expand-contract recipe no longer renames a live column and backfills in batches. The broken autovacuum entry is split out. Safe-migration rules (`lock_timeout`, `NOT VALID`/`VALIDATE`, `CONCURRENTLY`), PostgreSQL 17/18 features, Prisma/Drizzle triggers and current Redis/Valkey guidance added.
- `scripts/check_freshness.py`: new validator. Fails when a standards file has no `last_reviewed` date (or a SKILL.md no `targets`) and warns past 90 days, so drift is visible before the next audit.
- `scripts/cook_telemetry.py`: drops bare non-path entries (the `x/x` records) and records `unspecified` unless the intent is a vocabulary label.
- `vocab/tag-vocabulary.json`: `drizzle`, `valkey`, `pgbouncer`, `supavisor` route to database.
- `install.sh`: manifest regenerated to ship `scripts/check_freshness.py`.

---

## [Unreleased] — 2026-08-11 · Docs agree on how many standards there are, and a typo stops distracting readers

**docs: correct the domain count in the release notes and fix a README typo.**

- `RELEASES.md`: the v1.0.0 highlight and the New section both said "thirteen technology areas", counting the Global shelf among the domains. The README badge and flag list say twelve, which is the right count — Global is a cross-cutting floor, not a domain. Both lines now read "twelve areas plus a global set". The published v1.0.0 GitHub release body was updated to match, so the two don't disagree.
- `README.md`: `tpyes` → `types` in the caching paragraph.

## [Unreleased] — 2026-08-11 · Public docs stop promising a security shelf that nobody receives

**docs(mkpub): refresh README, SECURITY and llms.txt against the current repo.**

- `README.md`: the Available Standards table and the FAQ both advertised the granular security library, but `standards/security/` is gitignored and excluded from the installer manifest — a stranger installing cook never gets it. Both places now say so plainly and point at `standards/global/refs/security.md`, which does ship and loads on every default run.
- `SECURITY.md`: scope rewritten rather than patched, because the surface genuinely grew. It now covers both agents (Claude Code and the OpenAI Codex CLI) and, more importantly, discloses that the installer writes outside its own install directory — the `~/.agents/skills/cook` symlink and the marked block in `~/.codex/config.toml`, with the `COOK_NO_CODEX=1` opt-out. Supported-versions section updated now that `v1.0.0` is tagged.
- `llms.txt`: `RELEASES.md` indexed, and `CHANGELOG.md` re-described as the per-commit technical log now that release history lives elsewhere. All existing links verified against disk.
- `LICENSE.md`: no change — the 2026 copyright year still matches the repo's first and latest commits.

## [Unreleased] — 2026-08-11 · Someone already running cook can see there's a newer version without leaving the README

**docs(readme): add v1.0.0 release blurb to the header.**

- `README.md`: marked `<!-- mkpub:release v1.0.0 -->` block between the centered header and the `___` rule, using GitHub's `> [!NOTE]` alert so it renders as a bounded card on github.com and stays skippable for first-time readers. Leads with Codex CLI support — the change that matters to an existing user — and carries the installer one-liner as the update CTA plus a link to `RELEASES.md`. The marker is load-bearing: later `--release` or `--update` runs replace this block rather than stacking a second one.

## [Unreleased] — 2026-08-11 · Release notes land — a user can see what changed for them without reading the commit log

**docs(release): add `RELEASES.md` with inaugural v1.0.0 notes.**

- `RELEASES.md`: new user-facing release-notes page, separate from this technical changelog. The v1.0.0 section summarises the full history since the 2026-05-19 initial commit — thirteen domain shelves, explicit flag and prose invocation, the one-line installer, caching and payload budgeting, opt-in local telemetry, and dual-agent support for Claude Code and the OpenAI Codex CLI. Written in user voice: no file names, no internal machinery.
- `.claude/kermit/pref.json`: kermit re-initialised for this repo. Records this changelog's own format (unnumbered `## [Unreleased] — <date> · <outcome>` entries with a bold conventional-commit line and path-led bullets) as a custom protocol, so future entries match the existing ~30 rather than switching to kermit's default numbered style. Gate mode set to `flash`; the merge-to-main guard was declined. Both kermit files stay local — the `.claude/` ignore rule covers them.

## [Unreleased] — 2026-08-11 · Local agent workspace stays local — private notes can't be committed by accident

**chore(git): untrack `.claude/`, `.codex/`, `.serena/` and `CLAUDE.local.md`.**

- `.gitignore`: ignore the whole `.claude/` directory and `CLAUDE.local.md`, so per-machine agent config and private project instructions never enter the repo. The narrower `.claude/kermit/state.json` rule is dropped as redundant.
- `.gitignore`: `.codex/` and `.serena/` join the same block — sibling agent workspaces that were still untracked-and-visible, one `git add .` away from being committed by accident.
- `.claude/kermit/pref.json`: removed from tracking (kept on disk) — kermit's config is now local-only, matching its already-ignored `state.json`.

## [Unreleased] — 2026-08-09 · Codex CLI compatibility — one install, two agents

**feat(cook): OpenAI Codex CLI support via the shared Agent Skills standard.**

- `install.sh`: two new post-install steps. `cook_link_codex` symlinks `~/.agents/skills/cook` → the install dir so Codex discovers the same tree (never destructive — a pre-existing real directory is warned about and left alone; `COOK_NO_CODEX=1` opts out). `cook_write_codex_containment` hides the per-domain standards shelves from Codex's skill picker — Codex registers every nested `SKILL.md` as a top-level skill (verified live via `codex debug prompt-input`) — by rewriting an idempotent marker block of `[[skills.config]] … enabled = false` entries in `~/.codex/config.toml`, globbing shelves at install time so untracked shelves (security) are covered.
- `SKILL.md`: description now front-loads the domain and task keywords (React → CSS, refactor → review) because Codex matches implicitly on the description alone and truncates from the end; `metadata.triggers` and the body untouched, so Claude Code behavior is unchanged.
- `agents/openai.yaml`: new Codex invocation-policy file (`allow_implicit_invocation: true`).
- `scripts/gen_install_files.py`: `agents/` added to the manifest prefixes; manifest regenerated (129 entries, `standards/security/` still excluded).
- `README.md` / `ARCHITECTURE.md`: Codex usage section (`$cook`, `/skills`, flags-as-prose) and dual-agent install-layout note.
- `.gitignore`: ignore `update/` working docs (plus the pre-existing `.tokensave` line).

## [Unreleased] — 2026-07-20 · Public-facing docs land — a stranger gets a header, license, security policy, and an agent index

**docs(cook): add README header + badges, LICENSE, SECURITY, and llms.txt.**

- `README.md`: merge in the public-facing scaffolding without touching the existing prose or the dedication — a figlet `ansi_shadow` title above the banner, a badge row (license · domains · concerns · last-commit), a nav strip, an `llms.txt` pointer, a mermaid "How it Works" diagram (parse-verified), and new **How to update**, **FAQ**, **License**, and **Acknowledgments** sections. Acknowledgments credits the prior art the standards compress — OWASP (Cheat Sheets/ASVS/Top 10/CWE), Airbnb's JavaScript style guide, Clean Code/Architecture + SOLID/DRY, WCAG, IETF RFCs (7807), and the linters, patterns, and libraries each shelf encodes; every credit is grounded in a grep of `standards/`.
- `LICENSE.md`: MIT, © 2026 Andy Chan. Bare license text so GitHub's detector matches it.
- `SECURITY.md`: private-advisory reporting for `ndisisnd/cook`, a distributed-from-`main` support policy, and a scope section grounded in what cook actually touches (local compiler, curl-pipe installer, local telemetry; no server or credentials).
- `llms.txt`: an agent index with absolute raw URLs — Docs (SKILL + both protocols), Reference (architecture, flags, vocab, global floor, telemetry), and Optional (license, changelog, installer). Every path verified to exist.
- `.claude/kermit/pref.json`, `.gitignore`: migrate kermit to the split config/state layout — volatile runtime state moves out of the committed pref into a git-ignored `state.json`.

---

## [Unreleased] — 2026-07-11 · Domain flag + its own sub-refs loads a ref subset, not the full shelf

**feat(cook): resolve `--<domain> --<domain>:<ref>` to the SKILL.md floor + named refs only.**

- `refs/protocol-explicit.md`: a bare domain flag paired with ≥1 of its own `--<domain>:<ref>` flags now resolves to `standards/<domain>/SKILL.md` + only the named refs; the full shelf is suppressed. Previously the bare flag expanded to the full shelf regardless, so pairing it with a sub-ref loaded everything — making scoped selection impossible. Three invariants stay explicit: bare domain **alone** still loads the full shelf; a sub-ref **alone** still loads that ref with no SKILL.md; `--global`/concern/prose rules are untouched.
- `FLAG-LIST.md`, `README.md`: consistency edits. `README.md` already documented the floor+named-subset result (`--react --react:hooks` → SKILL.md + `hooks.md` only), so `protocol-explicit.md` was internally contradicting it — this reconciles the two.
- Motivation: lets callers (e.g. the msg `eng`/`plan-em` skills) emit diff-scoped sub-ref flags that load a genuine subset instead of the full shelf. Source-verified: `--macos` = 8 sections, `--macos --macos:architecture-and-state --macos:distribution` = 3, `degraded: []`.

---

## [Unreleased] — 2026-07-10 · Auto-mode routing stops seeing truncated file paths

**fix(cook): slice the porcelain status prefix before stripping it.**

- `scripts/cook_cache.py`: fix `git_files()` dropping the first character of every worktree-modified path, and accept `--project` on `write`/`heal`.
  - `line.strip()` ran before `line[3:]`, so the leading space in git's status column (`" M .gitignore"`) was removed first and the slice then ate the path's first character — yielding `gitignore`. Only the shapes with a leading space (` M` worktree-modified, ` D` worktree-deleted) were corrupted; `M `, `??` and `UU` sliced correctly by accident, which is why this survived unnoticed. Because `git diff --name-only HEAD` contributed the correct path to the same set, `signals.files` carried both the correct and the truncated spelling.
  - Rename entries (`R  old.py -> new.py`) were added verbatim as a single bogus path; the destination is now taken.
  - `signals.files` feeds the fingerprint basis, so corrected paths shift the cache key: entries written under a truncated fingerprint are now unreachable and every affected project pays a one-time recompile. This narrows the `B2` backwards-compat guarantee in `fingerprint()`'s docstring. Harmless in practice — freshness is checksum-based, so the orphans are never hit again and are invalidated wholesale on the next vocab or index change.
  - `--project` was accepted by `lookup`/`classify` but rejected by `write`/`heal`, costing two bash round-trips per compile. It is now accepted and ignored (suppressed from `--help`): the routing cache is anchored to `COOK_ROOT` and keyed by fingerprint alone, so a per-project cache does not exist to wire it up to.
- `.gitignore`: ignore `token-cut/` — the token-analysis working notes stay untracked.

---

## [Unreleased] — 2026-07-09 · Installing cook no longer trips GitHub's rate limit

**fix(install): fetch the repo as a single tarball instead of 128 per-file requests.**

- `install.sh`: fetch the whole repo as one `codeload.github.com` tarball, expand it into a temp dir, and copy the runtime files from there — the same code path `COOK_SRC` already used.
  - Fixes the `429` that hit every cold install: fetching the 128 runtime files one-by-one from `raw.githubusercontent.com` tripped its per-IP rate limit at ~100 requests, so the tail of the install failed. Reproduced at request #101.
  - Removed the `--retry 5 --retry-all-errors` flags and the three-attempt backoff loop. They were added for CDN-propagation lag, but amplified the rate limiting — each `429` fired up to five more requests into the same saturated window. A tarball is generated from git at the ref, so it has no propagation lag to ride out.
  - Added an `EXIT` trap that removes the temp dir on every path, and explicit failure messages for a dead download vs. a corrupt archive.
- `README.md`: add `tar` to the documented requirements — extraction is now a hard dependency on the download path.

---

## [Unreleased] — 2026-07-08 · Cook status leads with the standards you fire most

**refactor(telemetry): lead the `--status` breakdown with top standards.**

- `scripts/cook_telemetry.py`: reorder the `status` output so the **top standards** section prints first, followed by folder (fires touching it) and then intent — the most actionable ranking now leads.
- `README.md`, `ARCHITECTURE.md`, `refs/telemetry.md`: update the documented breakdown ordering to match (standards → folder → intent).

---

## [Unreleased] — 2026-07-08 · Installer rides out CDN lag and can install offline from a local clone

**build(install): local-source mode + per-file retry hardening.**

- `install.sh`: new `COOK_SRC=/path/to/cook` mode copies the runtime files from a local clone instead of fetching from `raw.githubusercontent.com` — instant, no network, and immune to the CDN-propagation lag that follows a fresh push (a full local install runs in ~0.5s vs. minutes of retries). Fixes the post-push reinstall loop.
- `install.sh`: CDN downloads now use `curl --retry 5 --retry-delay 2 --connect-timeout 10` plus `--retry-all-errors` (feature-detected so older curl still works), and the installer retries **only the still-failed files** with backoff instead of re-rolling all 128. Transient 404/5xx during propagation now self-heal silently.
- `install.sh`: curl feature-detection reads the full `--help all` output (`grep >/dev/null`) rather than `grep -q`, which early-exits and closes the pipe, racing curl's write and flaking to a false negative. Failure output now lists the offending files and points at the `COOK_SRC` fallback.

---

## [Unreleased] — 2026-07-08 · Telemetry goes per-repo — `cook --init` gives a repository its own local log

**feat(telemetry): local-first telemetry scope with `--init`.**

- `scripts/cook_telemetry.py`: new `init` subcommand creates + enables a **local** store at `<project>/telemetry/telemetry.json` (idempotent — preserves existing records, re-enables). New `resolve_store()` resolves **local-first**: a project store, once initialised, wins over the global `<cook-root>/telemetry/telemetry.json`; every subcommand now takes `--project <dir>` for resolution and `--global` to force the install store. `status` reports the active scope (`local`/`global`).
- `refs/protocol-cook.md`: Step 0 recognises `--init` and threads `--project <dir>` into every telemetry call and the post-compile record step, so a repo's fires record to its own log.
- `refs/telemetry.md`: documents the local-first scope model, the `--init` flag, and the `--project` / `--global` args on the record step and management flags.
- `README.md`, `FLAG-LIST.md`, `ARCHITECTURE.md`: document `--init`, local-vs-global resolution, and the scope arguments.

---

## [Unreleased] — 2026-07-08 · Cook can log what it fires — an opt-in, off-by-default telemetry trail

**feat(telemetry): opt-in usage log for cook fires.**

- `scripts/cook_telemetry.py`: new helper with `enable` / `disable` / `status` / `record` subcommands. Stores a single `telemetry/telemetry.json` under the cook root (peer to `.agent-skills/`) holding the `enabled` flag and a `records` array. `record` captures the intent, the raw prompt, and the standards extracted (folder → the `SKILL`/`refs/<name>` standards loaded within it); it is a silent no-op when disabled and is wrapped so it can never fail a fire. `status` prints total fires and ranked breakdowns by intent, folder, and individual standard. Corrupt or absent stores degrade to a fresh default.
- `refs/telemetry.md`: protocol contract — the Step 0 management-flag interception and the best-effort record step, with the `record` arg semantics (intent from `vocab/intent-vocabulary.json`, prompt, mode, and the same `--skills` list passed to the compiler).
- `refs/protocol-cook.md`: add **Step 0** — intercept `--enable-telemetry` / `--disable-telemetry` / `--status` before routing (alone they run and terminate; combined with load args they run first, then normal loading proceeds) — and a best-effort record step at the end of Step 6, after `heal`.
- `README.md`, `FLAG-LIST.md`, `ARCHITECTURE.md`: document the flags, storage, and record semantics; new Management flag section and Telemetry architecture section.
- `install.sh`: ship `cook_telemetry.py` (chmod + FILES manifest regenerated, 126 → 128 entries picking up `refs/telemetry.md`).
- `.gitignore`: ignore `telemetry/` — local runtime data, never committed or shipped.

---

## [Unreleased] — 2026-07-08 · Cook recognizes more code-task signals — new intents and richer tag aliases route more work to the right standards

**refactor(vocab): expand intents, dedupe and extend tag aliases.**

- `vocab/intent-vocabulary.json`: add `write-styles`, `upgrade-dependency`, `configure-ci`, and `write-docs` intents so styling, dependency, CI, and docs tasks classify distinctly.
- `vocab/tag-vocabulary.json`: extend react (`dialog`, `menu`, `tabs`), graphql (`scalar`, `input type`, `payload`, `global id`, `batch`), typescript (`satisfies`, `as const`, `discriminated union`, utility types), swift (`actor`, `data race`, `strict concurrency`, `Swift 6 migration`), and macos (`Keychain`, `SF Symbols`, `Dynamic Type`, packaging) aliases; drop redundant case-variant duplicates (`JWT`, `CSRF`, `XSS`, `OWASP`, `PII`, …); refresh the routing `_note` to describe the global-shelf routing and the parity-check allowlist.

---

## [Unreleased] — 2026-07-07 · Installer manifest generates itself — fresh installs stop silently missing files

**build(install): generate FILES manifest from the working tree.**

- `scripts/gen_install_files.py`: new generator — derives the `FILES=()` array from `git ls-files --cached --others --exclude-standard` filtered to the runtime surface (`SKILL.md`, `refs/`, `vocab/`, `scripts/`, `standards/`), so gitignored content (the security shelf, dev dirs) is excluded automatically. Run it after adding or removing any runtime file.
- `install.sh`: manifest regenerated, 114 → 126 entries. Picks up `refs/protocol-explicit.md`, the three new domain refs from the SKILL.md diets, and files the hand-maintained list had already silently drifted past: `nextjs/refs/app-router.md`, `i18n.md`, `pages-router.md` and friends, `swift/refs/interop.md`, `macos/refs/localization.md`, `macos/refs/windows-and-scenes.md`.

---

## [Unreleased] — 2026-07-07 · Vocabulary is the single routing source, and generic keywords no longer over-match

**refactor(vocab): trim generic aliases, single-source concern routing.**

- `vocab/tag-vocabulary.json`: ~45 over-generic aliases removed — dart no longer fires on `!`/`naming`/`convention`, typescript on `type`/`interface`/`async`/`import`/`export`/`union`, nextjs on `session`/`cookie`/`fetch`/`action`/`metadata` and five others, graphql on `query`/`input`/`payload`/`batch`/`loader`/`authorization`, react on `store`/`act`/`screen`/`lazy` and three others, plus flutter/nodejs/database generics. Every false match loaded a whole shelf into the payload. The `deprecat` stem became `deprecated`/`deprecation` (the word-bounded matcher can't hit stems). Arrays re-inlined: 13.3KB → 11.7KB. Note: the vocab checksum change staleness-invalidates existing cache entries by design — each surface re-classifies once, mechanically, then re-caches.
- `standards/global/_INDEX.md`: the Concern Match keyword table — a near-verbatim copy of the vocab aliases policed by a dedicated parity-checker — replaced with a pointer to the vocab. One source of truth; the parity-drift class is gone.
- `standards/security/_INDEX.md` (untracked shelf, change local-only): scope header documents that the shelf is deliberately unrouted in auto mode; 11 checklists for stacks cook has no domain for (Django, Java, PHP, Ruby, .NET) moved to `archive/security-unrouted/` and their framework rows collapsed.

---

## [Unreleased] — 2026-07-07 · macOS, Swift, and GraphQL entry files fit the always-loaded budget

**refactor(standards): slim macos, swift, graphql SKILL.md into refs.**

A domain's `SKILL.md` loads unconditionally on any domain match, so a fat entry file defeats selective ref loading. All three now sit at ≤8.2KB with every rule preserved verbatim (rule counts audited before/after: macos 245=245, swift 286=286, graphql tables 19=19).

- `standards/macos/SKILL.md`: 17.6KB → 8.2KB. P1 HIG sections and P0 deep detail moved into topical refs; one-line rules + pointers remain.
- `standards/macos/refs/`: `hig-conventions.md` new (Liquid Glass, undo/pasteboard/App Intents); `windows-and-scenes.md`, `performance-accessibility.md`, `architecture-and-state.md`, `sandbox-and-tcc.md`, `distribution.md` received the moved detail.
- `standards/macos/_INDEX.md`: new hig-conventions row; keywords extended on three existing rows.
- `standards/swift/SKILL.md`: 14.9KB → 8.2KB. Concurrency/memory/performance detail merged into their existing refs.
- `standards/swift/refs/`: `language-conventions.md` new (P1 naming + structure); `concurrency.md`, `memory-management.md`, `performance.md` received the moved P0 detail.
- `standards/swift/_INDEX.md`: new language-conventions row; concurrency and memory keywords extended.
- `standards/graphql/SKILL.md`: 13.6KB → 8.2KB. P1 operations/conventions and long P0 examples moved out.
- `standards/graphql/refs/`: `conventions.md` new (naming table, queries, subscriptions, interfaces, descriptions, resolver thinness); `schema-design.md` received the nullability/custom-scalar/mutation-payload/Node examples.
- `standards/graphql/_INDEX.md`: new conventions row; schema-design keywords extended.

---

## [Unreleased] — 2026-07-07 · Routing indexes carry routing only — migration history moved to archive

**refactor(standards): move index provenance tables to archive.**

- `standards/flutter/_INDEX.md`: 10.6KB → 3.8KB — the 22-sub-skill "Archived" provenance table (64% of the file, read by the LLM on every index scan) moved out.
- `standards/nextjs/_INDEX.md`: 9.4KB → 3.3KB — same treatment (65% of the file).
- `standards/react/_INDEX.md`: Archived section moved out (~0.8KB).
- `standards/dart/_INDEX.md`: Archived section moved out (~0.3KB).
- `archive/PROVENANCE.md`: new home for the four migration-history tables, preserved verbatim per domain so reviewers can still trace where pre-consolidation content was merged.
- `.gitignore`: added `archive/security-unrouted/` — files relocated out of the untracked security shelf stay untracked.

---

## [Unreleased] — 2026-07-07 · Protocol split: every run boots on 5.9KB instead of 15.2KB

**refactor(protocol): split core and explicit-mode protocol refs.**

- `refs/protocol-cook.md`: slimmed 15.2KB → 5.9KB. The Phase 1/2/3 dev-history note is gone, the corrupt-cache fallback is stated once instead of three times, and the Step 6 "Path list construction" block (a verbatim duplicate of the explicit-mode rules) is removed. Steps renumbered 1–6; Step 2 now runs the mechanical `classify` first with the LLM as fallback only; Step 6 compiles with `--out` and returns the summary envelope — the protocol now explicitly forbids inlining the payload content.
- `refs/protocol-explicit.md`: new 2.9KB ref holding arg parsing, the resolver call, and the explicit path-list rules — read only when `/cook` carries flags or prose, so the common auto path never pays for it. The prose path now runs `classify` before any index scan.
- `SKILL.md`: pointer updated for the two-file protocol.
- `ARCHITECTURE.md`: Step 6 description updated for the envelope return.

---

## [Unreleased] — 2026-07-07 · Classification is now mechanical — the model no longer reads the vocab on a cache miss

**perf(cache): add mechanical classify; make write --intent optional.**

- `scripts/cook_cache.py`: new `classify` subcommand matches prose + gathered signals against `tag-vocabulary.json` tag names and aliases (case-insensitive, word-bounded; single-character aliases ignored as noise) and folds in the resolver's domain/concern hints, printing `canonical_tags`, `routes`, per-tag match evidence, and `needs_llm` — the model reads the vocab only when no `domain:*` route resolves, saving ~3.6K input tokens on the common miss path. `write --intent` now defaults to `"unspecified"`: the label is diagnostic, stored on the entry, and never routes, so the per-miss LLM intent pick is retired.

---

## [Unreleased] — 2026-07-07 · Compiler returns a file envelope and enforces a payload budget

**perf(compile): add --out file envelope and --budget enforcement.**

- `scripts/cook_compile.py`: new `--out FILE` writes the assembled payload to disk and prints a compact summary envelope (`path`, `bytes`, `sections`, `degraded`, `metadata`) — the payload content no longer transits model context inline, cutting ~8–15K tokens per run and eliminating the output-side re-emit in sub-agent returns. New `--budget BYTES` actually enforces the previously dead `dropped_for_budget` field: over-budget sections drop lowest-priority first (domain refs → domain SKILLs → concerns; Universal never drops). Stdout JSON is now compact (no indent), and a `sections` header list was added to the output.

---

## [Unreleased] — 2026-07-03 · Add dedication footer to README

**docs(readme): append "Dedicated to JC 💕" footer.**

- `README.md`: added a dedication footer at the end of the file.
- `.claude/kermit/pref.json`: synced `last_logged_commit` tracking sha.

---

## [Unreleased] — 2026-07-03 · Install refs/protocol-cook.md, drop stray README FAQ heading

**build(install): install refs/protocol-cook.md, drop stray README FAQ heading.**

- `install.sh`: added `refs/protocol-cook.md` to `FILES` — closes the gap left by the `f782de0` protocol-extraction commit, which moved the file into the repo but never updated the installer manifest. Also prints `Dedicated to JC ♥` as the final line of installer output.
- `.gitignore`: added `standards/security/` so the shelf can't be swept into a future manifest-generation pass — the security library stays deliberately excluded from `install.sh` (see `a428cd9`); this only guards against future accidental re-inclusion.
- `README.md`: removed a dangling empty `## FAQ` heading with no body content underneath it.

---

## [f782de0] — 2026-07-03 · Extract cook protocol into refs/protocol-cook.md

**refactor(cook): move the operational protocol out of SKILL.md into a ref, leaving a thin entry point.**

- `SKILL.md`: slimmed from 342 to 57 lines. Keeps the YAML frontmatter (`name`, `description`, `metadata.triggers`) that drives skill discovery, plus the `# Cook Orchestrator` identity paragraph, and adds a mandatory pointer instructing the agent to read `refs/protocol-cook.md` and follow it exactly before acting. The protocol is not optional, so the pointer is imperative rather than a "see also".
- `refs/protocol-cook.md`: new file holding the full protocol moved verbatim — the mode branch table, Steps 0–6, and the Notes section. Prefixed with a `# Cook Protocol` heading so it reads standalone.
- `ARCHITECTURE.md`: the file tree under Overview now shows `SKILL.md` as the thin entry point with `refs/protocol-cook.md` as the protocol home.
- Net token cost is neutral on the execution path (the protocol is read on every invocation regardless); the win is a clean SKILL.md and consistency with the `standards/<domain>/` SKILL.md-plus-refs split. Nothing parses the SKILL.md body (`check_index_routes.py` only walks `standards/*/_INDEX.md`; the cache/compile scripts never read it), so the move is behaviour-preserving.
- `install.sh`: the manifest line adding `refs/protocol-cook.md` is left uncommitted alongside the in-flight `standards/security/` shelf edit, to be committed with that work.

---

## [a428cd9] — 2026-07-02 · Add css, swift, and macos shelves to the installer manifest

**build(install): fix stale `install.sh` manifest so fresh installs fetch the newer shelves.**

- `install.sh`: added the 10 `standards/css/*`, 8 `standards/swift/*`, and 8 `standards/macos/*` files to the hardcoded `FILES=()` download list, each placed in alphabetical position. Before this, `curl … | bash` installs silently omitted all three shelves (css from this session; swift/macos from the two prior commits). Verified the manifest now matches the on-disk tree with no stale or missing entries (excluding the `standards/security/` library, intentionally not bundled — `global/refs/security.md` covers the standalone case).

---

## [44210b9] — 2026-07-02 · Reposition css shelf docs as lightweight and principle-driven

**docs: align README and ARCHITECTURE with the css SKILL's lightweight framing.**

- `README.md`: the CSS row in Available Standards now leads with the principle-driven stance (CSS is styles, not correctness-critical) — the six battle-tested principles + minimal accessibility/security floor up front, with the ref topics reframed as on-demand depth rather than a flat coverage list.
- `ARCHITECTURE.md`: the css row in the Skills table repositioned to match.

---

## [0de0ce7] — 2026-07-02 · Add css domain shelf with Tailwind sub-standard

**feat(standards): add CSS presentation-layer standards with a TailwindCSS sub-standard.**

- `standards/css/`: SKILL.md — deliberately lightweight and principle-driven (CSS is styles, not correctness-critical): six battle-tested principles (keep specificity low, scope by default, tokenize, lay out with Flexbox/Grid, use the platform, compose over override) + a minimal non-negotiable floor (reflow/zoom, visible focus, motion/contrast, no untrusted input) + a "judgment, not dogma" stance — with depth pushed to eight refs:
  - `architecture.md`: `@layer` ordering, methodology selection (BEM/ITCSS/utility-first/CSS Modules), `@scope`, specificity strategy, file organization.
  - `layout.md`: Flexbox vs Grid, subgrid, container queries, logical properties, intrinsic sizing, `aspect-ratio`, fluid `clamp()` type, breakpoints.
  - `theming.md`: custom-property token layering, `color-scheme`/`light-dark()` dark mode, `oklch()`/`color-mix()`/relative colour, `@property`.
  - `performance.md`: compositor-only animation, `contain`/`content-visibility`, `will-change`, critical CSS, web-font loading.
  - `accessibility.md`: `:focus-visible`, `prefers-reduced-motion`, `forced-colors`/`prefers-contrast`, contrast, target sizes, screen-reader utilities.
  - `tailwind.md`: **the requested Tailwind sub-standard** — v4 CSS-first `@theme` (and v3 config), utility-first discipline, `cn()`/`tailwind-merge`, `cva` variants, arbitrary values, dark mode, plugins.
  - `tooling.md`: Stylelint, Prettier, PostCSS/Lightning CSS, `browserslist`, Sass `@use`/`@forward`, native nesting.
  - `security.md`: CSS injection, attribute-selector data exfiltration, third-party/`@import` risk, clickjacking overlays, user-generated-style sanitization (cross-links the security shelf).
- `scripts/cook_cache.py`: domain detection extended — `.css`/`.scss`/`.sass`/`.less`/`.pcss`/`.postcss` files hint the `css` shelf; Tailwind-in-JSX is caught by keyword routing so framework shelves still own their files and `css` co-loads only on Tailwind signals.
- `vocab/tag-vocabulary.json`: added the `css` tag → `domain:css` with cascade/layout/theming/a11y/Tailwind/tooling aliases.
- `ARCHITECTURE.md`, `README.md` (domain count 11→12), `FLAG-LIST.md`: updated to document the shelf and its `--css` (+ sub-ref) flags. The Tailwind CSS-authoring rules live here; framework styling integration (`next/font`, RSC, bundle) stays in `standards/nextjs/refs/styling-and-optimization.md`.

---

## [5f1d9be] — 2026-07-02 · Add swift and macos domain shelves

**feat(standards): add Swift 6 language standards and macOS app platform standards.**

- `standards/swift/`: SKILL.md + refs for concurrency (actors, Sendable, structured concurrency), memory-management (ARC), testing (Swift Testing), tooling (SwiftLint/swift-format/SPM), performance, and C/Obj-C interop.
- `standards/macos/`: SKILL.md + refs for architecture-and-state (Observation, SwiftData vs Core Data), windows-and-scenes, sandbox-and-tcc (entitlements, TCC, XPC), distribution (signing, notarization, Sparkle, MAS), performance-accessibility, and localization. Scoped to macOS only.
- `ARCHITECTURE.md` and `FLAG-LIST.md` updated to document the new shelves and their `--swift` / `--macos` (+ sub-ref) flags.
- `README.md`: domain count updated 9→11.
- `scripts/cook_cache.py`: domain detection extended — `.swift` files hint `swift`; `.entitlements` or `Info.plist` markers hint the `macos` platform shelf.
- `vocab/tag-vocabulary.json`: keyword routing aliases added for both new domains.

---

## [3aa98de] — 2026-05-28 · Compress OWASP security standards

**refactor(standards/security): compress OWASP standards to new template format.**

- All `standards/security/owasp/` and `standards/security/core/` files reformatted to the streamlined template (terse rules, no prose filler).
- `standards/security/SKILL.md`: concern-mapping table updated to match compressed filenames and new signal keywords.

## [77b2472] — 2026-05-28 · Comprehensive security standards library

**feat(standards/security): add OWASP and core security guidelines library.**

The `standards/security/` shelf is a granular security standards library. It is the deep counterpart to `standards/global/refs/security.md`, which remains a general-purpose standalone for light security concern routing. Use `standards/security/` for security-focused tasks; the global ref loads automatically for all other tasks.

- `standards/security/SKILL.md`: main entry point — 3 always-apply P0 rules (no hardcoded credentials, approved crypto, certificate hygiene) and a 30-concern routing table.
- `standards/security/_INDEX.md`: searchable index for prose-mode lookup across 100+ standards.
- `standards/security/core/`: 23 language-agnostic refs covering credentials, cryptography, auth/MFA, authorization, session management, input validation, client-side security, API/web services, data storage, file handling, logging, supply chain, CI/CD/containers, Kubernetes, IaC, mobile, MCP/AI, C/C++ safety, and framework specifics.
- `standards/security/owasp/`: 90+ OWASP cheat sheet refs covering injection, XSS/DOM-XSS, CSRF, OAuth2, JWT, SAML, IDOR, mass assignment, serialization, crypto storage, transport security, HTTP headers, Docker, Kubernetes, CI/CD, microservices, zero trust, and framework-specific sheets (Node.js, Django, Java, PHP, Ruby, .NET).
- `README.md`, `ARCHITECTURE.md`: updated to document the security shelf and note the global/granular distinction.

---

## [pending] — 2026-05-28 · `--global` shelf flag and `--domain:ref` sub-ref flags

**feat(cook): add `--global` and sub-ref `--<domain>:<ref>` flag modes for granular explicit loading.**

- `--global` loads the complete global shelf: `standards/global/SKILL.md` + all 8 concern refs. It is the only explicit-mode path that opts back into the P0 floor without triggering auto-detection.
- Sub-ref flags (`--react:hooks`, `--react:state-management`) load a single ref file from a domain shelf without loading the domain SKILL.md. Combine with the domain flag (`--react --react:hooks`) to load both. Sub-ref flags are valid for all domain shelves; the ref is validated against actual files on disk at runtime via `valid_sub_flags()`.
- `vocab/tag-vocabulary.json`: added `global` tag with `routes_to: ["shelf:global"]`; updated `_note` to document the three prefix categories (`concern:`, `domain:`, `shelf:`) and the sub-ref syntax.
- `scripts/cook_cache.py`: added `valid_domain_flags()` (returns domain-only flag names) and `valid_sub_flags(domain)` (enumerates ref stems from disk); updated flag validation in `cmd_lookup` to accept compound `domain:ref` tokens with domain and ref-stem checks; updated docstring.
- `SKILL.md`: Step 0 documents two flag forms (simple vs sub-ref); Step 0b adds `--global` routing and sub-ref routing rules; Step 6 path-list bullet updated.
- `README.md`: flags section gains Shelf and Sub-ref categories; examples table extended with `--global`, `--react:hooks`, and `--react --react:hooks` rows.
- `ARCHITECTURE.md`: Args section updated with simple-flag, sub-ref-flag, and `--global` descriptions.

---

## [pending] — 2026-05-28 · Explicit args support (`--flag` / prose)

**feat(cook): add explicit override modes to `/cook` — flags pin concerns/domains; prose triggers LLM-guided library search.**

Three invocation modes are now supported:

- **`auto`** (no args, existing behaviour): auto-detects the change surface from git + manifests, loads global P0 + matched concerns + matched domains. Unchanged from the pre-feature protocol.
- **`explicit-flags`** (`/cook --security`, `/cook --react --nextjs`, etc.): bypasses auto-detection and P0. Each flag loads exactly the named shelf — concern flags load `standards/global/refs/<concern>.md`; domain flags load `standards/<domain>/SKILL.md` + all `standards/<domain>/refs/*`. Cache participates (fingerprint includes flags). Valid flag names are derived at runtime from `vocab/tag-vocabulary.json` `routes_to`; an unknown flag exits non-zero with usage.
- **`explicit-prose`** (`/cook refactor the OAuth callback`, `/cook --react fix re-renders`): the LLM picks refs from the relevant `_INDEX.md` tables. With flags, the LLM narrows within those shelves; without flags, the LLM scans the whole library. No cache read or write — prose is intentionally uncacheable. P0 is not loaded.

**P0 trade-off:** any explicit flag or prose argument skips the global P0 floor. The contract is "load exactly what I named." Default `/cook` keeps the floor.

- `SKILL.md`: new Step 0 (arg parsing, mode branch table, Steps 0a–0c). Step 2 notes P0 is default-protocol-only. Step 5 notes it is skipped on `explicit-prose`. Step 6 path-list gains an Explicit path bullet.
- `scripts/cook_cache.py`: new `valid_flags()` (runtime-computed from vocab); `fingerprint()` accepts optional `flags` (empty/absent → byte-identical basis, no cache flush); `cmd_lookup` gains `--flag`/`--prose` with three-mode logic; `cmd_write` records `flags` and `mode` on entries.
- `ARCHITECTURE.md`: new **Args** section with mode table and cache-key extension description.
- `README.md`: new **Usage** subsection with flag reference, six worked examples, and P0 trade-off note.
- `vocab/tag-vocabulary.json`: `_note` updated — `routes_to` targets double as the public `--flag` namespace; renaming one is a breaking CLI change.
- `verify/check-cook-args.py` (new): 25-assertion test suite (D1–D7) covering flag namespace closure, fingerprint backwards-compat, fallback suppression, prose skip-cache, unknown-flag error, cache round-trip, and two-domain composition.

---

## [pending] — 2026-05-25 · Remove review standard

**refactor(cook): remove `standards/review/` and all live routing references to it.**

- `SKILL.md`: removed Step 2 (review-code intent fast path); renumbered Steps 3–7 → 2–6; updated all internal cross-references. Removed `review` from the keywords list and updated the description.
- `ARCHITECTURE.md`: removed Step 2 section, removed `review/` from the directory tree, removed the `review` row from the Skills table, and removed the `review` Refs subsection. Updated Step 1 hit-path cross-reference.
- `README.md`: removed the Review row from the Available Standards table; rewrote the Step 3 description to remove review-specific language.
- `vocab/intent-vocabulary.json`: removed the `review-code` intent entry; 10 intents remain.
- `standards/global/_INDEX.md`: removed the Notes line redirecting to `standards/review/SKILL.md`.
- `chef/eval_set.json`: adapted cases 7 and 11 from `review-code` to `harden-security`; stripped `standards/review/SKILL.md` from `skills_include`; rewrote grading checks; added `"note"` fields recording the original test purpose.
- `chef/eval_benchmark.json`: updated `notes` fields for cases 7 and 11 to record the adaptation.
- `chef/eval_issues.json`: updated issue-010 to remove the review-specific example.
- `verify/done/check-vocab-parity.py`: removed the `EXCLUDE = {"review"}` guard (no `standards/review/_INDEX.md` exists to exclude); fixed `ROOT` path computation (was off by one level after script was moved to `verify/done/`).
- All verification checks pass: 0 `review-code` intent entries in eval set, 10 intents in vocab, 531/531 index keywords covered, 77/77 route targets resolve.
- `install.sh`: removed stale `standards/review/` entries; added missing `standards/nodejs/` and `standards/supabase/` to match disk.

---

## [8c7763b] — 2026-05-25 · Concern-ref enumeration and path-traversal guard

**fix(cook): enumerate all 8 fallback concern refs explicitly; add path-traversal bounds check in compiler.**

- `SKILL.md` Step 4 now lists all 8 `standards/global/refs/` concern files (`architecture.md`, `api-design.md`, `error-handling.md`, `security.md`, `auth.md`, `performance.md`, `debug.md`, `cicd.md`) as the single authoritative enumeration. The previous list omitted `auth.md` and `cicd.md`, causing partial loads on the fallback/greedy path (the only recorded eval failure, case 9).
- Step 1b and Step 7 fallback branches now reference "all 8 concern refs enumerated in Step 4" instead of the ambiguous "full/broad concern set."
- `scripts/cook_compile.py` now resolves each skill path and checks it is within `cook_root` before reading. A path that escapes the root (e.g. `../../outside.md`) is added to `degraded` and skipped — previously such a path would be read and its content silently included in the payload if the file existed.

---

## [pending] — 2026-05-24 · Node.js runtime domain

**feat(standards): add nodejs runtime domain (event loop, streams, async rejection lifecycle, process signals, supply chain).**

- Added `standards/nodejs/` — a new `domain:nodejs` covering Node runtime mechanics only. It co-loads with `typescript` for `.ts` server entries and links to neighbouring refs instead of restating API, auth, security, performance, CI, or database rules.
- Added four refs: `refs/runtime-safety.md` (event loop, streams/backpressure, worker threads, Buffer safety, graceful shutdown), `refs/async-errors.md` (promise rejection lifecycle, callback/timer/event-boundary throws, global handlers, timeouts), `refs/tooling.md` (runtime/package-manager pinning, frozen installs, env validation, structured logging), and `refs/testing.md` (Node service/CLI/integration/network-boundary tests).
- Routing: added a `nodejs` tag to `vocab/tag-vocabulary.json` routing to `domain:nodejs`, added `standards/nodejs/_INDEX.md`, and added precise cook triggers (`**/*.cjs`, `server.{ts,js,mjs,cjs}`, `app.{ts,js,mjs,cjs}`, `**/*.server.{ts,js,mjs,cjs}`) without broad `.mjs`, routes, or controllers triggers.
- Resolver: patched `scripts/cook_cache.py` so `.cjs` resolves `nodejs` by extension, while `.ts`/`.js`/`.mjs` require a server-framework manifest plus a server entry/path and no frontend path. TypeScript server entries add `nodejs` alongside `typescript`, never instead of it; browser React and generic routes paths do not load `nodejs`.
- Cache: new framework/domain hints shift the fingerprint basis → one cold rebuild on first run after this change; stale checksum entries are not served as hits.
- Docs: added `nodejs` to the `ARCHITECTURE.md` standards tree, Skills table, and Refs index, and to the `README.md` Available Standards table.
- Vocab parity holds at 519/519 (`verify/check-vocab-parity.py`); route targets resolve (79/79 across 11 indexes, `scripts/check_index_routes.py`).
- Plan: `improve/standards/cook-feat-standards-nodejs.md`; acceptance: `improve/standards/cook-feat-standards-nodejs-acceptance.md`.

---

## [pending] — 2026-05-24 · Supabase platform domain

**feat(standards): add supabase platform domain (RLS, anon/service_role boundary, Postgres/Edge functions, CLI migrations).**

- Added `standards/supabase/` — a new `domain:supabase` covering the Supabase platform contract only (it co-loads on top of `database`, which keeps all generic Postgres rules). `SKILL.md` carries 13 P0 rules (7 RLS, 3 keys/client boundary, 3 Postgres/Edge function) each with a review `Signal:`, 2 signal-bearing P1 workflow rules, and 1 `P1 (design)` Realtime rule
- Added six refs: `refs/rls.md` (enable-on-create, per-operation policies, `SELECT`+`UPDATE` pairing, `WITH CHECK`, `(select auth.uid())` wrapping, `app_metadata` vs `user_metadata`, indexing predicate columns), `refs/keys-and-clients.md` (anon vs service_role boundary, public-env pitfalls, SSR admin-client separation), `refs/database-functions.md` (`SECURITY INVOKER`/`DEFINER` + `search_path = ''`), `refs/edge-functions.md` (Deno, `verify_jwt`, secrets, connection pooling), `refs/migrations.md` (CLI workflow, RLS-as-SQL, storage/Realtime policies), and `refs/checklist.md` (pre-deploy review gate). De-duplicated against `database` and `global/refs/auth.md` — bordering rules link rather than restate
- Routing: added a `supabase` tag to `vocab/tag-vocabulary.json` (25 platform aliases — `row level security`, `service_role`, `auth.uid`, `verify_jwt`, `security definer`, …) routing to `domain:supabase`. Deliberately left `rls`, `migration`, `postgres`, `index`, `transaction` on the `database` tag so the two co-load with no vocabulary theft. Added `standards/supabase/_INDEX.md` (file-pattern + keyword rows for the SKILL and all six refs), `supabase/**` to cook's `SKILL.md` `triggers.files`, and `supabase` to cook's trigger keywords
- Resolver: patched `scripts/cook_cache.py` so a `supabase/migrations/*.sql` change resolves **both** `database` and `supabase` (co-load), `supabase/functions/**` resolves `supabase`, and a manifest (`supabase/config.toml` or `@supabase/supabase-js` dep) lists `supabase` in `frameworks`. The supabase detection is a **separate second pass** after the extension chain (so the `.sql` arm can't consume the file first — the CG-1 failure mode) and is **segment-anchored** (`startswith("supabase/")` / `"/supabase/" in low`) so look-alikes like `mysupabase/x.ts` do not falsely load, while nested `src/lib/supabase/client.ts` correctly does
- Cache: new framework/domain hints shift the fingerprint basis → one cold rebuild on first run after this change (existing `routing.json` entries go stale, none served as a stale hit)
- Docs: added `supabase` to the `ARCHITECTURE.md` Skills table, `standards/` tree, and Refs index, and to the `README.md` Available Standards table
- Vocab parity holds at 502/502 (`verify/check-vocab-parity.py`); route targets resolve (74/74 across 10 indexes, `scripts/check_index_routes.py`)
- Plan: `improve/standards/cook-feat-standards-supabase.md`; acceptance: `improve/standards/cook-feat-standards-supabase-acceptance.md`

---

## [31e6810] — 2026-05-24 · One-line installer

**feat(install): add installation script and README setup guide.**

- Added `install.sh` — a `curl … | bash` installer that downloads cook's full file set (SKILL.md, vocab, scripts, and all `standards/**` skills + refs) into `~/.claude/skills/cook/`, with a `COOK_DIR` override for a custom destination; requires `curl` and `python3`
- Added a "Requirements" / setup section to `README.md` documenting the one-line install command and the `COOK_DIR` override

---

## [0151218] — 2026-05-24 · cook skill robustness improvements

**fix(cook): add error handling and clarify protocol steps.**

- Added error handling for failed script runs in the cache-lookup step — non-zero exit or unparseable JSON now treated as `miss` with `confidence: low`, continuing to Step 1c without crashing
- Clarified Step 1c to explicitly read `vocab/intent-vocabulary.json` and `vocab/tag-vocabulary.json` before classifying
- Expanded Step 2 cache-hit path to load both `standards/global/SKILL.md` and `standards/review/SKILL.md`, write the cache entry with both skill paths, and compile both via Step 7 — invoking agent now receives a compiled payload, not a bare file reference

---

## [5c11b34] — 2026-05-24 · Auth code examples + service-to-service auth

**feat(standards): add Secure Patterns examples and a Service-to-Service Auth section to auth.md.**

- Added a `## Secure Patterns` section to `standards/global/refs/auth.md` — five TypeScript good/`// Never:` snippets (token storage, argon2id hashing, JWT verification with pinned `algorithms`+`aud`/`iss`, constant-time comparison, client-credentials service token), closing the style gap with `security.md` (which already carried examples; auth.md had none)
- Added a `## Service-to-Service Auth` section — two P0 rules with `Signal:`s (mTLS / short-lived client-credentials token, never a long-lived shared static API key [API2]; receiving service verifies caller identity via mTLS cert or token `aud`+`iss`, never network reachability alone [zero-trust]) and one `P1 (design)` rule (scope/rotate service credentials, source from a secret manager)
- Extended the `auth.md` intro summary and Anti-Patterns block (static shared API keys; trusting network reachability over caller identity). OWASP intro mapping unchanged — S2S maps to API2, already listed
- Routing: added 12 service-auth aliases to `tags.auth.aliases` in `vocab/tag-vocabulary.json` (mtls/mutual tls, client credentials, service-to-service/m2m/machine-to-machine, api key, service account, workload identity, zero-trust); added five keywords (`mtls, client credentials, service-to-service, api key, service account`) to the `refs/auth.md` row in `global/_INDEX.md`; extended the `auth` References blurb in `global/SKILL.md`
- Vocab parity holds at 466/466 (`verify/check-vocab-parity.py`); route targets resolve (66/66, `scripts/check_index_routes.py`)
- Plan: `improve/standards/cook-feat-standards-1.3.md`; verify: `improve/standards/cook-feat-standards-1.3-verify.md`

---

## [5c11b34] — 2026-05-24 · Close auth coverage gaps (brute-force, JWT verification, password reset, enumeration, OAuth state, MFA, password policy)

**feat(standards): close auth coverage gaps surfaced by the security.md OWASP tables.**

- Closed the gap between what `security.md`'s OWASP tables advertise and what `auth.md` prescribes. Added P0 rules (each with a `Signal:`) to `standards/global/refs/auth.md`: brute-force/rate-limiting on auth endpoints (A04/API4), JWT signature verification — pinned algorithm, reject `alg:none`, validate `aud`/`iss` (A08/API2), OAuth `state` + exact-match `redirect_uri` (A01/API2), single-use/short-expiry password-reset tokens with session invalidation (API6), account-enumeration uniformity, and constant-time secret comparison
- Added two `P1 (design)` rules: MFA + step-up re-auth for sensitive actions, and an input-side password policy (NIST 800-63B length floor + breached-password check)
- Updated the `auth.md` intro OWASP mapping `A01/A02/A07 + API2/API5` → `A01/A02/A04/A07/A08 + API2/API4/API5/API6`; extended the Anti-Patterns block
- Reconciled `security.md`: expanded the "lives in auth.md" cross-reference note (brute-force/rate-limiting, JWT verification, password-reset now owned by auth.md) and stated the OWASP tables stay as the master detection reference — no rule duplication
- Routing: extended `tags.auth.aliases` in `vocab/tag-vocabulary.json` (mfa/2fa/multi-factor/step-up, brute force/lockout, password reset/forgot password/account recovery, password policy/breached password, redirect_uri, user enumeration, timing-safe); added six keywords (`mfa, 2fa, brute force, lockout, password reset, password policy`) to the `refs/auth.md` row in `global/_INDEX.md`; extended the `auth` References blurb in `global/SKILL.md`. Deliberately did **not** add bare `rate limit` (owned elsewhere — avoids a cross-concern collision)
- Vocab parity holds at 461/461 (`verify/check-vocab-parity.py`); route targets resolve (66/66, `scripts/check_index_routes.py`)
- Plan: `improve/standards/cook-feat-standards-1.2.md`; verify: `improve/standards/cook-feat-standards-1.2-verify.md`

---

## [24195ed] — 2026-05-24 · Add cicd cross-cutting concern; route CI workflow files in cook

**feat(standards): add cicd cross-cutting concern; route CI workflow files in cook.**

- Added `standards/global/refs/cicd.md` (`concern:cicd`) — the vendor-neutral pipeline baseline: fail-fast gating order, blocked merges on failing checks, per-job timeouts + run cancellation, PR/secret-exposure rules, secrets-from-vault, and artifact promotion; 7 rules, each carrying a `Signal:` for review mode, staged-rollout/rollback tagged `P1 (design)`
- De-duplicated the platform refs: removed the shared timeout/fail-fast/secrets rule prose from `flutter/refs/cicd.md` (kept Fastlane, `.aab`/`.ipa`, `subosito/flutter-action`, the workflow examples) and trimmed the generic CI prose from `nextjs/refs/tooling.md` (kept Docker/standalone, `.next/cache`, telemetry); both now point to the global baseline
- Routing: added a `cicd` tag (`routes_to: ["concern:cicd"]`) to `vocab/tag-vocabulary.json`; added a `refs/cicd.md` Concern Match row to `global/_INDEX.md`; listed `cicd` in `global/SKILL.md` References; noted in `flutter/_INDEX.md` that a Flutter CI task loads `domain:flutter` + `concern:cicd` together
- Cook activation: added `.github/workflows/**`, `**/*.yml`, `**/*.yaml` to cook `SKILL.md` `metadata.triggers.files` so a CI-only change in any repo (not just Flutter/Next.js) reaches cook; the broad YAML glob only governs activation — concern routing stays precise (below)
- Mechanical concern detection (`scripts/cook_cache.py`): added a `derive_concerns()` path + `CONCERN_PATTERNS` (GitHub Actions, GitLab CI, Jenkins, Fastlane, Azure, Bitbucket) kept separate from `domain_hints` (no category leak); a recognised CI file emits `concern_hints: ["cicd"]` and floors confidence to `high`; `concern_hints` added to the fingerprint basis and `SKILL.md` Step 5 notes the pre-selection
- Cache impact: adding `concern_hints` to the fingerprint basis changes every hash, so the cache cold-rebuilds once — entries re-resolve on next use, no error
- Vocab parity holds at 455/455 (`verify/check-vocab-parity.py`); route targets resolve (66/66, `scripts/check_index_routes.py`)

---

## [b571dcc] — 2026-05-24 · Add auth cross-cutting concern; move auth keywords off security

**feat(standards): add auth cross-cutting concern; move auth keywords off security.**

- Added `standards/global/refs/auth.md` (`concern:auth`) — OAuth/PKCE flows, token & session storage, CSRF, RBAC deny-by-default, and credential hashing; every P0 rule carries a detection signal, refresh-rotation/scopes tagged `P1 (design)`, OWASP A01/A02/A07/API2/API5 referenced (not restated)
- De-duplicated `security.md`: removed the `localStorage` token-storage rule and the auth-on-routes / role-guard rules (now in `auth.md`); renamed `## Auth & Ownership` → `## Ownership Scoping`; added a cross-reference to `auth.md`. `security.md` keeps injection, CORS, SSRF, XSS, the OWASP tables, and the SAST scans
- `global/SKILL.md`: kept the `localStorage` token rule as a P0 always-on baseline line; added `auth` to the References section; scoped the `security` reference blurb to non-auth topics
- Routing: added an `auth` tag (`routes_to: ["concern:auth"]`) to `vocab/tag-vocabulary.json` and moved `auth, token, jwt, session, cookie, role, csrf, SameSite` off the `security` tag (one owner per keyword); added a `refs/auth.md` Concern Match row to `global/_INDEX.md` and trimmed the moved keywords from the `security` row
- Vocab parity holds at 445/445 (`verify/check-vocab-parity.py`)
- Note: `git` from the original plan set was dropped (human-process gate, collides with `commit-this` + CHANGELOG workflow); `cicd` is Part 2, shipped separately

---

## [ce3c96e] — 2026-05-24 · Cook robustness — Phase 3 (self-heal + fallback)

**Added cache self-heal, hard-failure fallback routing, and a mechanical route-target validator (`feat/cook-robustness`).**

- Feature 7 self-heal: added `heal` subcommand to `scripts/cook_cache.py` that reconciles an entry's `degraded` flag with the compiler's fresh read result, rewriting atomically only when the set changed (clears when a file is fixed, updates when a new read fails); mechanical, no LLM, safe on the cache-hit fast path
- Component 8 hard-failure fallback: `load_routing()` now returns `(routing, corrupt)` distinguishing an unparseable cache (corrupt) from a cold miss; `lookup` emits `status: fallback` on corruption so the agent degrades to greedy routing instead of silently rebuilding
- Added `scripts/check_index_routes.py` — a mechanical CI/pre-commit validator that walks every `standards/*/_INDEX.md`, extracts each route target cook loads, and fails the build on a dangling path (catches rename-without-index-update drift)
- `SKILL.md` Step 7 updated with the `heal` reconcile call, partial-load semantics, and the corrupt-cache fallback path

---

## [8c63370] — 2026-05-24 · Cook robustness — Phase 0 + Phase 1 + Phase 2

**Added the routing vocabulary, fingerprint-first cache resolver, and mechanical compilation layer (`feat/cook-robustness`).**

- Phase 0: added `vocab/tag-vocabulary.json` (14 canonical tags routing to `domain:*`/`concern:*`, seeded from every `_INDEX.md` keyword column at full coverage parity — 432/432) and `vocab/intent-vocabulary.json` (11-label closed set)
- Phase 1: added `scripts/cook_cache.py` — a mechanical resolver (`lookup`/`write`, no LLM) that gathers signals via the T1/T2/T4/T5 cascade + extension disambiguation, builds a fingerprint from raw observable signals (no intent label), and checks the cache before any classification; cache entries carry vocab + index checksums and are written atomically
- Phase 2: added `scripts/cook_compile.py` — a mechanical compilation script (no LLM) that takes a comma-separated path list, deduplicates, buckets into Universal/Domain/Concern, strips YAML frontmatter, and concatenates with terse section headers; output is a JSON envelope `{content, degraded, metadata}`; `SKILL.md` Step 7 updated to invoke it via a single Bash call
- Added `improve/` and `.agent-skills/` to `.gitignore`

---

## [001e8ef] — 2026-05-23 · Standardise _INDEX.md format

**Closed verify-[14] by applying five formatting rules across five AUTO-GENERATED `_INDEX.md` files.**

- Rule 1: updated comment header from `frontmatter` → `frontmatters` in `database`, `react`, and `nextjs` (the em dash variant in `nextjs` was also corrected from ` - ` to ` — `)
- Rule 2: added `(auto-check against the file you are editing)` parenthetical to `## File Match` heading in `database` and `react`
- Rule 3: replaced all `->` table arrows with `→` in `nextjs`
- Rule 4: removed the `## Loading Instructions` heading line from `flutter`, `nextjs`, and `react` (blockquotes left in place)
- Rule 5: renamed `## Deprecated (pending removal)` → `## Archived` in `dart`
- `global` and `review` intentionally untouched (custom formats)

---

## [0a23e59] — 2026-05-21 · Fix root SKILL.md TypeScript row accuracy

**Closed verify-[13] by correcting two documentation inaccuracies in the root `SKILL.md` Step 6 TypeScript domain row.**

- Replaced the stale "no index" parenthetical with accurate wording: cook bypasses the auto-generated `_INDEX.md` and loads the SKILL directly
- Added an explicit inline note that `**/*.tsx` is excluded from the TypeScript domain by design — those files are covered by the React or Next.js domains

---

## [3f2cc8e] — 2026-05-21 · Harden and archive React consolidation

**Closed verify-[12] by making the consolidated React skill authoritative, hardening active refs, and archiving the deprecated `react-*` sub-skills.**

- Added current React hook guidance for full Rules of Hooks coverage, `useEffectEvent`, `useSyncExternalStore`, `useId`, `useLayoutEffect`, stale async cleanup, and compiler-era memoization
- Fixed active examples and guardrails for stable context provider values, accessible compound widgets, TanStack Virtual layout, Trusted Types/safe sinks, SSR JSON escaping, cookie/CSRF nuance, TanStack Query defaults, Redux Toolkit, Jotai, RTL async/absence/timer rules, and hooks linting
- Regenerated `standards/react/_INDEX.md` keywords/loading notes and marked old React sub-skills as archived source trace
- Moved all deprecated `standards/react/react-*` folders to `archive/react/` using `git mv`, preserving their refs and evals verbatim
- Deliberately did not carry old Zustand token persistence, client-only rate limiting as a security control, unsafe script CSP guidance, duplicate weak examples, or stale missing-ref links into active refs

---

## [5005e0f] — 2026-05-21 · React refs: improve examples and cross-cutting concerns

**Modernized React ref examples, added missing cross-cutting guidance, and archived verify-[11] to open verify-[12].**

- `refs/component-patterns.md` — replaced the Compound Component example (Select → Accordion) with a factory-function context guard, added `event.preventDefault()` to the uncontrolled form example, added a Boolean Props section warning against impossible-state flag combinations and `&&`-with-zero renders
- `refs/performance.md` — added `useDeferredValue` example for urgent-vs-deferred inputs, `content-visibility: auto` CSS tip for large off-screen sections, and an RSC `cache()` deduplication pattern for server reads
- `refs/security.md` — added explicit `eval()`/`new Function` prohibition, added an Input Validation Boundary section (client-side validation is UX only; validate on the server), added `Permissions-Policy` header to the CSP example
- `refs/state-management.md` — added Jotai to the state-tool decision table, added provider memoization pattern (`useMemo`/`useCallback` on Context value), added rule against persisting tokens or secrets in Zustand/Redux/`localStorage`
- `refs/testing.md` — added shallow-rendering prohibition and real-provider guidance, added a Mocking Heavy Dependencies section with a framer-motion stub example
- Archived `verify/verify-[11.1].md` → `verify/done/` and created `verify/verify-[12].md`

---

## [87cc89c] — 2026-05-21 · Fix Next.js consolidation verification gaps

**Closed the verify-[11.1] follow-up gaps in the consolidated Next.js standard without changing archived source folders.**

- Replaced a server-side own-API cache example with direct DAL/database access using cache tags
- Updated App Router examples to use Next 15 async `params` handling
- Restored dropped source guidance for Auth.js/Clerk selection, `dynamicParams`, route colocation, Pages Router API status codes, and DAL error handling
- Documented `X-XSS-Protection` as legacy source guidance and kept CSP/output escaping as the active recommendation
- Kept the root cook router wording that loads matched domain skills plus refs because reverting it would reintroduce stale sub-skill routing after the Next.js consolidation

---

## [67ab48b] — 2026-05-21 · Consolidate nextjs domain into single-skill structure

**Collapsed 18 Next.js sub-skill folders into one `SKILL.md` + 13 topic refs, matching the single-skill domain shape used by Flutter, React, Dart, TypeScript, Global, Database, and GraphQL. All superseded files are preserved in `archive/nextjs/` for review.**

- Created `standards/nextjs/SKILL.md` with Router Decision guidance, P0 rules for RSC boundaries, data fetching/access, App Router conventions, and security/auth, plus P1 rules for rendering/caching and Server Actions
- Created 13 flat refs under `standards/nextjs/refs/`: `app-router`, `pages-router`, `server-components`, `data-fetching`, `rendering-and-caching`, `server-actions`, `security`, `state-management`, `styling-and-optimization`, `testing`, `architecture`, `i18n`, `tooling`
- Merged overlapping domains: authentication + security, data-access-layer + data-fetching, rendering + caching, styling + optimization, and upgrade + tooling
- Carried forward the high-risk orphan/shared refs: `data-access-layer/refs/patterns.md`, `rendering/refs/SUSPENSE_BAILOUT.md`, `pages-router/refs/feature-sliced-design-pages.md`, and `architecture/refs/RSC_BOUNDARIES.md` as the single `server-components` boundary home
- Modernized examples where the source already pointed to Next 15/16 behavior: async request APIs, Cache Components / `'use cache'`, `cacheLife()`, `useActionState`, and direct service/DAL calls instead of internal API fetches
- Regenerated `standards/nextjs/_INDEX.md` to the AUTO-GENERATED format with File Match, Loading Instructions, and archived source trace
- Moved all 18 `nextjs-<name>/` folders to `archive/nextjs/` using `git mv`, preserving `SKILL.md`, `refs/`, and `evals/` contents verbatim

---

## [8f4c60c] — 2026-05-21 · Refine React consolidation audit

**Validated the verify-[10] React ref extraction against the legacy `react-*` sources and tightened the active refs where the migration introduced ambiguity or internal conflicts.**

- `SKILL.md` — softened arbitrary component-size, one-component, and prop-drilling rules into responsibility-based guidance while preserving the original intent
- `refs/component-patterns.md` — replaced a `key={i}` render-props example with an explicit `getKey` contract so it no longer conflicts with the stable-key rule
- `refs/hooks.md` — tightened `useLocalStorage`, `useWindowSize`, `useIntersectionObserver`, and `usePrevious` examples for latest-state updates, hydration safety, memoized options, and clearer typing
- `refs/security.md` — made the safe-link URL validation example exception-safe and SSR-safe
- `refs/tooling.md` — clarified the `why-did-you-render` snippet as a Vite example and used `import.meta.env.DEV`

---

## [8f4c60c] — 2026-05-21 · React ref-extraction gap fix (verify-[10])

**Closed the source-coverage gaps the verify-[10] audit found in the React consolidation, satisfying verify-[8] §3 before the deprecated `react-*/` folders are archived. All changes are additive to the active React skill.**

- Created `standards/react/refs/hooks.md` — a 7th ref with the custom-hooks library extracted from `react-hooks/refs/REFERENCE.md`, rewritten as typed TypeScript: `useLocalStorage`, `useDebounce`, `useWindowSize`, `useOnClickOutside`, `useIntersectionObserver`, `usePrevious`, `useToggle`. Each carries its correctness note (cleanup, exhaustive deps, SSR-safe access) (10-A · HIGH)
- `SKILL.md` — appended a `hooks` entry to the References list
- `refs/performance.md` — added a "Native Image Lazy-Loading" note (`loading="lazy"`, `decoding="async"`) in the Reduce Bundle Size section, deferring `next/image` to the nextjs domain (10-C · LOW)
- `_INDEX.md` — added a `react → hooks ref` File Match row and a Loading Instruction line for the new ref
- Documented deliberate drop (10-B): `createRateLimiter` ("Rate Limiting on Client") from `react-security/refs/REFERENCE.md` is **not** carried over — client-side rate limiting is not an enforceable security control (trivially bypassed; the server owns rate limits) and would imply false assurance in a security ref

---

## [d01640c] — 2026-05-21 · Flutter refs: resolve conflicts and fill gaps

**Fixed two critical conflicts and three gap/cross-reference issues across `standards/flutter/refs/`. No content deleted; all changes are additive edits or priority demotions.**

- `refs/navigation.md` — Added "Router Decision Rule" table at top; demoted GetX Navigation from P0 to P1 (HIGH), resolving the dual-P0 conflict with go_router
- `refs/state-management.md` — Renamed BLoC state template headings (Union ✅ PREFERRED, Flat ⚠️ LIMITED USE, Equatable ⚠️ LEGACY); inserted "Which to use" guidance block between Union and Flat sections
- `refs/architecture.md` — Added "Which Architecture to Use" decision table at top with 5 criteria and an explicit default ("Feature-Based for new projects")
- `refs/design-system.md` — Added idiomatic `Row(spacing:)` note to Spacing section with ✅/⚠️ examples and cross-reference to SKILL.md § P1 Idiomatic Flutter
- `refs/security.md` — Added `SecurityModule` DI snippet after raw `FlutterSecureStorage()` example; added cross-reference to `refs/dependency-injection.md § Third-Party Modules`
- `refs/error-handling.md` — Added scoping note to Repository Error Mapping section pointing to `refs/networking.md § Token Refresh Pattern` for global HTTP concerns

---

## [8995082] — 2026-05-21 · Consolidate flutter domain into single-skill structure

**Collapsed 22 flutter sub-skill folders into one `SKILL.md` + 13 topic refs, matching the dart/graphql exemplar shape. All superseded files are preserved in `archive/flutter/` for review.**

- Created `standards/flutter/SKILL.md` with always-on P0 rules (design system, error handling) and P1 rules (widgets, idiomatic Flutter, performance), plus a References section listing all 13 refs
- Created 13 flat refs under `standards/flutter/refs/`: `state-management`, `navigation`, `architecture`, `networking`, `error-handling`, `dependency-injection`, `design-system`, `localization`, `notifications`, `security`, `concurrency`, `cicd`, `testing`
- Merged conflicting go_router skills (`flutter-navigation` P1 + `flutter-go-router-navigation` P0) into a single unified go_router section in `refs/navigation.md`
- Carried forward 3 previously orphaned refs: `dls-modular-pattern.md` and `monolithic-pattern.md` into `refs/design-system.md`; `repository-mapping.md` into `refs/architecture.md`
- Confirmed 5 broken `REFERENCE.md` indexes (dangling targets that never existed) — no content carried; files preserved in archive
- Regenerated `standards/flutter/_INDEX.md` to AUTO-GENERATED format with File Match table, Loading Instructions, and Archived section referencing `archive/flutter/`
- Moved all 22 `flutter-<name>/` folders to `archive/flutter/` (repo root) using `git mv`, preserving full history; no files deleted
- `cook/SKILL.md` Flutter row already resolves to `standards/flutter/_INDEX.md`; no change required

---

## [56c3d70] — 2026-05-21 · Align skill-routing with keyword-driven model

**Fixed a dangling reference left in the review skill routing after the keyword-driven refactor.**

- Rewrote `standards/review/refs/skill-routing.md` to drop the `--frontend`/`--backend`/`--full-stack` mode flags and match concern refs via `standards/global/_INDEX.md` instead
- Replaced the mode-flag table with a Surface-to-Skills Mapping (concern refs + domain skills, additive union)
- Updated worked examples to load specific concern refs instead of mode-flag invocations
- Added §6 "Post-Verification Audit" to `verify-[6].md` and moved it into `verify/done/`

---

## [d290dac] — 2026-05-21 · Make cook a keyword-driven orchestrator

**cook now detects what a task touches by keyword and composes standards from concern refs — mode flags are gone.**

- Rewrote the top-level `SKILL.md` as a keyword-driven orchestrator: receive summary → detect review intent → extract keywords → load global P0 → match concern refs → detect domains → compile
- Removed the `--frontend`/`--backend`/`--full-stack` mode flags and the P1 mode section from `standards/global/SKILL.md`
- Converted `standards/global/_INDEX.md` into a Concern Match table (keyword + file pattern → concern ref)
- Folded the frontend/backend layer rules into concern refs: `architecture.md`, `security.md`, `performance.md`

---

## [d679bf1] — 2026-05-21 · Add changelog and verify-[6] plan

**Introduced a root changelog and captured the next verification plan as a standalone artifact.**

- Added `CHANGELOG.md` to track notable repository changes in reverse chronological order
- Added `verify/verify-[6].md` with the verification plan for the latest standards restructuring work

---

## [93f14d2] — 2026-05-20 · Consolidate standards into domain-based structure

**All skill files and references are now organized by domain — one skill entry point per domain, shared refs in a flat folder.**

- Merged separate PostgreSQL, MongoDB, and Redis skills into a single `standards/database/SKILL.md`
- Moved all database reference files into `standards/database/refs/` with vendor prefixes (e.g. `postgresql-best-practices.md`, `redis-checklist.md`)
- Collapsed all global sub-skills (api-design, architecture, code-review, coding-principles, debug, error-handling, owasp, performance, security-audit, security-standards) into a single `standards/global/SKILL.md` backed by consolidated `standards/global/refs/` files
- Added a new React consolidated `standards/react/SKILL.md` with full refs: component-patterns, performance, security, state-management, testing, tooling
- Added GraphQL refs for testing and tooling
- Moved completed verification artifacts into `verify/done/`

---

## [46aa432] — 2026-05-20 · Update review skill routing

**Small update to wire the new code review skill into the global index.**

- Updated `standards/global/_INDEX.md` to reference the new review skill
- Updated `standards/global/code-review/SKILL.md` with routing adjustments
- Updated `standards/review/SKILL.md` trigger language

---

## [4415cda] — 2026-05-20 · Add findings-first code review skill

**A new structured code review skill that outputs findings before explanations.**

- Created `standards/review/SKILL.md` — the main review skill definition
- Created `standards/review/_INDEX.md` — index for review standards
- Added reference files: `finding-severity.md`, `report-format.md`, `review-lenses.md`, `skill-routing.md`
- Added `review-plan.md` — the review workflow plan
- Updated root `SKILL.md` to include the new review skill

---

## [da88c8a] — 2026-05-20 · Reorganize TypeScript and add global standards

**TypeScript skills are consolidated into a single skill; global standards directory added.**

- Added `.gitignore`
- Updated Dart skill and its refs (testing, tooling)
- Added `standards/global/SKILL.md` and `standards/global/_INDEX.md` — new top-level global standards entry point
- Added unified `standards/typescript/SKILL.md` replacing four separate sub-skills
- Added new TypeScript ref files: `security.md`, `testing.md`, `tooling.md`
- Removed old TypeScript sub-skill directories: `typescript-best-practices`, `typescript-language`, `typescript-security`, `typescript-tooling`
- Added `verify/verify-[1].md` — first verification artifact

---

## [aeb9765] — 2026-05-19 · Rename context folders to refs

**Every skill's supporting files moved from `context/` to `refs/` — cleaner, more descriptive naming.**

- Renamed all `context/` directories to `refs/` across all skill domains: dart, database, flutter, global, graphql, nextjs, react, typescript
- Updated all `SKILL.md` files to point to `refs/` instead of `context/`
- No content changes — purely a folder rename

---

## [58c4303] — 2026-05-19 · Initial commit

**First commit — the full standards library from scratch.**

- Added `AGENTS.md` and root `SKILL.md`
- Added **Dart** standards with testing and tooling context
- Added **Database** standards: MongoDB (anti-patterns, best-practices, checklist, implementation, postgres-comparison), PostgreSQL (anti-patterns, best-practices, checklist, implementation, sql-gotchas), Redis (best-practices, checklist)
- Added **Flutter** standards: auto-route navigation, BLoC state management, CI/CD, concurrency, dependency injection, design system, error handling, feature-based clean architecture, GetX navigation, GetX state management, go-router navigation, idiomatic flutter, layer-based clean architecture, localization, navigation, notifications, performance, Retrofit networking, Riverpod state management, security, testing, widgets
- Added **Global** standards: API design, architecture, code review, coding principles, debug, error handling, OWASP (web + API), performance, security audit, security standards
- Added **GraphQL** standards: performance, schema design, security
- Added **Next.js** standards: app router, architecture, authentication, caching, data access layer, data fetching, i18n, optimization, pages router, rendering, security, server actions, server components, state management, styling, testing, tooling, upgrade guide
- Added **React** standards: component patterns, hooks, performance, security, state management, testing, tooling, TypeScript integration
- Added **TypeScript** standards: best practices, language features, security, tooling
