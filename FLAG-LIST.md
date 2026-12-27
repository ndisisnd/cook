# Cook Flag Reference

Complete list of every valid `/cook` flag. Generated from `vocab/tag-vocabulary.json`, `standards/*/refs/` and (for `--python` and `--go`) `stacks/<name>/refs/` at runtime — this file is a snapshot; the vocab and disk are the source of truth.

---

## Passing flags to the script

An agent does not need the flag grammar. It passes the raw text after `/cook` unchanged:

```
python3 scripts/cook_run.py --project <dir> --args '--react --react:hooks fix re-renders'
```

- `--args` splits the text: a token that starts with `--` is a flag until a bare `--`; every other token is prose. `--args -` reads the text from stdin.
- `--flag <name>` (no dashes) and `--prose <text>` still work and merge with `--args`.
- An unknown flag exits 1 with `Error: unknown flag '<x>'` and the valid flag list on stderr.
- `--explain` adds an `explain` object to the envelope: why each file loaded, and why sibling files did not.
- `--consumer <label>` on `cook_run.py` names who the payload is for. It is stored on the telemetry record, and `--status` shows a "By consumer" block. It is not a `/cook` flag: callers pass it to the script.
- `python3 scripts/cook_compile.py slice --payload <file> --section <header|rel>` prints only the named sections of a compiled payload (see `refs/payload-reuse.md`).
- Grammar for parsing by hand: [`refs/protocol-explicit.md`](refs/protocol-explicit.md). Path-list rules for building the list by hand: [`refs/protocol-manual.md`](refs/protocol-manual.md).

---

## Management

These flags do not load standards — they manage the optional telemetry log, set
the project up or update cook, and terminate (unless combined with load args, in which case they
run first). The agent routes them ([`refs/protocol-cook.md`](refs/protocol-cook.md)
Step 0); `cook_run.py` rejects them. Telemetry: [`refs/telemetry.md`](refs/telemetry.md).

| Flag | Action |
|---|---|
| `--init` | Initialise a **local** telemetry store for this repo (creates + enables); its cook calls then record locally instead of in the global store |
| `--enable-telemetry` | Turn on the usage log (local store if the repo is `--init`-ed, else global) |
| `--disable-telemetry` | Turn off the usage log; existing records are kept |
| `--status` | Print telemetry stats to the console (local or global, whichever is active) |
| `--setup [--stack web\|python\|go\|rust\|kotlin] [--pm npm\|pnpm\|yarn\|bun] [--part ROOT=STACK\|custom\|skip] [--off PIECE,…] [--use-cook KEY] [--prefs FILE] [--choices FILE]` | Set the project up: runs `cook_stack.py setup` as a dry run and shows one table per part (every piece with cook's recommendation, what you have today, and a choice). The agent asks only the `ASK` rows, then applies on your yes. `--off` turns pieces off (`lint`, or `api:floor.<rule>` for one part); `--use-cook` switches one of your settings to cook's; `--part` picks the stack for one folder (repeatable). Protocol: [`refs/protocol-setup.md`](refs/protocol-setup.md) |
| `--setup --custom` | Custom setup: the agent serves a menu (`cook_stack.py setup --custom --menu --json`) and you pick every piece. Nothing is pre-ticked; cook's pick is marked on each question. Answers go back as a choices file (`--choices`) |
| `--update` | Update cook itself to the latest published version: shows what's new, installs it and removes files cook no longer ships. Runs `scripts/cook_update.py` and stops, even with other args. To update the tools cook set up in a project, use `cook_stack.py update` |
| `--update --check` | Say what an update would change, and change nothing |

---

## Shelf

| Flag | Loads |
|---|---|
| `--global` | `standards/global/SKILL.md` + all 11 concern refs (P0 + full concern set) |

---

## Concerns

Each concern flag loads a single ref from `standards/global/refs/`. No P0 SKILL.md loads.

| Flag | Loads |
|---|---|
| `--ai` | `standards/global/refs/ai.md` |
| `--api-design` | `standards/global/refs/api-design.md` |
| `--auth` | `standards/global/refs/auth.md` |
| `--cicd` | `standards/global/refs/cicd.md` |
| `--crypto` | `standards/global/refs/crypto.md` |
| `--error-handling` | `standards/global/refs/error-handling.md` |
| `--event-tracking` | `standards/global/refs/event-tracking.md` |
| `--feature-flags` | `standards/global/refs/feature-flags.md` |
| `--integrations` | `standards/global/refs/integrations.md` |
| `--monitoring` | `standards/global/refs/monitoring.md` |
| `--security` | `standards/global/refs/security.md` |

---

## Domains

A bare domain flag **alone** loads `standards/<domain>/SKILL.md` + every ref that has no file pattern in the domain `_INDEX.md` (these always load) + every ref whose file pattern matches the files the task touches (`--path`, else the git diff) or whose `content:` signal occurs in a touched source file (for example `@testing-library` in a normal `.tsx` file loads `react/testing`).  
A ref with file patterns or content signals and no match is skipped. Structural refs (tooling, testing) carry patterns; concept refs (hooks, security, state) do not and always load.  
With no file signals it falls back to the full shelf and the envelope carries `fallback_reason: "no_file_signals"`.  
With prose, the refs matched by the prose keywords are added.  
`--<domain>:all` loads the full shelf: `standards/<domain>/SKILL.md` + all refs. Use it when you want every ref regardless of the files.  
A sub-ref flag (`--<domain>:<ref>`) **alone** loads only that one ref — no SKILL.md.  
Pairing a bare domain flag with one or more of its **own** sub-ref flags loads the SKILL.md floor + **only** the named refs (the full shelf is suppressed): `--react --react:hooks` → `standards/react/SKILL.md` + `standards/react/refs/hooks.md` only.  
`--ios` and `--macos` also load the shared `apple` shelf (signing, privacy manifests, Keychain, SwiftUI state, accessibility, localization) the same way: a bare platform flag adds `apple` as a bare flag, `--ios:all` or `--macos:all` adds `--apple:all`. A sub-ref flag alone (`--ios:testing`) adds nothing. Naming an `--apple` flag yourself turns the automatic add off.

### `--android`

Loads the Android shelf only; add `--kotlin` for the language rules.

| Flag | Loads |
|---|---|
| `--android` | `standards/android/SKILL.md` + refs matched by the touched files or a `content:` signal in them (full shelf if there are no file signals) |
| `--android:all` | `standards/android/SKILL.md` + all refs |
| `--android:build` | `standards/android/refs/build.md` |
| `--android:compose` | `standards/android/refs/compose.md` |
| `--android:platform-and-play` | `standards/android/refs/platform-and-play.md` |
| `--android:security` | `standards/android/refs/security.md` |

### `--apple`

| Flag | Loads |
|---|---|
| `--apple` | `standards/apple/SKILL.md` + refs without file patterns + refs matched by the touched files (full shelf if there are no file signals) |
| `--apple:all` | `standards/apple/SKILL.md` + all refs |
| `--apple:tooling` | `standards/apple/refs/tooling.md` |

### `--bash`

Bash and `sh` scripts, found by extension or first line. The vocabulary tag is `shell-script`, so "run this in bash" loads nothing.

| Flag | Loads |
|---|---|
| `--bash` | `standards/bash/SKILL.md` + refs matched by a `content:` signal in a touched shell file (full shelf if there are no file signals) |
| `--bash:all` | `standards/bash/SKILL.md` + all refs |
| `--bash:portability` | `standards/bash/refs/portability.md` |

### `--cloudflare`

| Flag | Loads |
|---|---|
| `--cloudflare` | `standards/cloudflare/SKILL.md` (the shelf has no refs) |
| `--cloudflare:all` | `standards/cloudflare/SKILL.md` |

### `--css`

| Flag | Loads |
|---|---|
| `--css` | `standards/css/SKILL.md` + refs without file patterns + refs matched by the touched files (full shelf if there are no file signals) |
| `--css:all` | `standards/css/SKILL.md` + all refs |
| `--css:accessibility` | `standards/css/refs/accessibility.md` |
| `--css:architecture` | `standards/css/refs/architecture.md` |
| `--css:layout` | `standards/css/refs/layout.md` |
| `--css:performance` | `standards/css/refs/performance.md` |
| `--css:security` | `standards/css/refs/security.md` |
| `--css:tailwind` | `standards/css/refs/tailwind.md` |
| `--css:theming` | `standards/css/refs/theming.md` |
| `--css:tooling` | `standards/css/refs/tooling.md` |

### `--dart`

| Flag | Loads |
|---|---|
| `--dart` | `standards/dart/SKILL.md` + refs without file patterns + refs matched by the touched files (full shelf if there are no file signals) |
| `--dart:all` | `standards/dart/SKILL.md` + all refs |
| `--dart:testing` | `standards/dart/refs/testing.md` |
| `--dart:tooling` | `standards/dart/refs/tooling.md` |

### `--database`

| Flag | Loads |
|---|---|
| `--database` | `standards/database/SKILL.md` + refs without file patterns + refs matched by the touched files + the file of the engine the project uses (full shelf if there are no file signals) |
| `--database:all` | `standards/database/SKILL.md` + all refs |
| `--database:migrations` | `standards/database/refs/migrations.md` |
| `--database:mysql` | `standards/database/refs/mysql.md` |
| `--database:postgresql` | `standards/database/refs/postgresql.md` |
| `--database:sqlite` | `standards/database/refs/sqlite.md` |

### `--electron`

| Flag | Loads |
|---|---|
| `--electron` | `standards/electron/SKILL.md` (the shelf has no refs) |
| `--electron:all` | `standards/electron/SKILL.md` |

### `--flutter`

| Flag | Loads |
|---|---|
| `--flutter` | `standards/flutter/SKILL.md` + refs without file patterns + refs matched by the touched files (full shelf if there are no file signals) |
| `--flutter:all` | `standards/flutter/SKILL.md` + all refs |
| `--flutter:architecture` | `standards/flutter/refs/architecture.md` |
| `--flutter:cicd` | `standards/flutter/refs/cicd.md` |
| `--flutter:localization` | `standards/flutter/refs/localization.md` |
| `--flutter:navigation` | `standards/flutter/refs/navigation.md` |
| `--flutter:networking` | `standards/flutter/refs/networking.md` |
| `--flutter:notifications` | `standards/flutter/refs/notifications.md` |
| `--flutter:state-management` | `standards/flutter/refs/state-management.md` |
| `--flutter:testing` | `standards/flutter/refs/testing.md` |

### `--go`

The Go rules are the go stack's own, read in place from `stacks/go/`, like Python's. When the project already holds the setup copy (`.claude/skills/cook-go/`), every `stacks/go/` file is left out and the envelope carries `project_copies: ["go"]`. The vocabulary tag is `golang`, so "make it go faster" loads nothing.

| Flag | Loads |
|---|---|
| `--go` | `stacks/go/SKILL.md` + refs matched by a `content:` signal in a touched `.go` file (full shelf if there are no file signals) |
| `--go:all` | `stacks/go/SKILL.md` + all refs |
| `--go:http` | `stacks/go/refs/http.md` |
| `--go:sql` | `stacks/go/refs/sql.md` |

### `--graphql`

| Flag | Loads |
|---|---|
| `--graphql` | `standards/graphql/SKILL.md` + refs without file patterns + refs matched by the touched files (full shelf if there are no file signals) |
| `--graphql:all` | `standards/graphql/SKILL.md` + all refs |
| `--graphql:schema-design` | `standards/graphql/refs/schema-design.md` |
| `--graphql:security` | `standards/graphql/refs/security.md` |
| `--graphql:tooling` | `standards/graphql/refs/tooling.md` |

### `--ios`

| Flag | Loads |
|---|---|
| `--ios` | `standards/ios/SKILL.md` + refs without file patterns + refs matched by the touched files (full shelf if there are no file signals) + the shared `apple` shelf the same way |
| `--ios:all` | `standards/ios/SKILL.md` + all refs + the full `apple` shelf |
| `--ios:background-and-notifications` | `standards/ios/refs/background-and-notifications.md` |
| `--ios:distribution` | `standards/ios/refs/distribution.md` |
| `--ios:navigation-and-ui` | `standards/ios/refs/navigation-and-ui.md` |
| `--ios:privacy-and-accounts` | `standards/ios/refs/privacy-and-accounts.md` |
| `--ios:testing` | `standards/ios/refs/testing.md` |

### `--kotlin`

| Flag | Loads |
|---|---|
| `--kotlin` | `standards/kotlin/SKILL.md` + refs matched by the touched files or a `content:` signal in a `.kt`/`.kts` file (full shelf if there are no file signals) |
| `--kotlin:all` | `standards/kotlin/SKILL.md` + all refs |
| `--kotlin:backend` | `standards/kotlin/refs/backend.md` |
| `--kotlin:coroutines` | `standards/kotlin/refs/coroutines.md` |
| `--kotlin:testing` | `standards/kotlin/refs/testing.md` |

### `--kubernetes`

| Flag | Loads |
|---|---|
| `--kubernetes` | `standards/kubernetes/SKILL.md` + refs without file patterns + refs matched by the touched files (full shelf if there are no file signals) |
| `--kubernetes:all` | `standards/kubernetes/SKILL.md` + all refs |
| `--kubernetes:helm-kustomize` | `standards/kubernetes/refs/helm-kustomize.md` |

### `--macos`

| Flag | Loads |
|---|---|
| `--macos` | `standards/macos/SKILL.md` + refs without file patterns + refs matched by the touched files (full shelf if there are no file signals) + the shared `apple` shelf the same way |
| `--macos:all` | `standards/macos/SKILL.md` + all refs + the full `apple` shelf |
| `--macos:distribution` | `standards/macos/refs/distribution.md` |
| `--macos:sandbox-and-tcc` | `standards/macos/refs/sandbox-and-tcc.md` |
| `--macos:windows-and-scenes` | `standards/macos/refs/windows-and-scenes.md` |

### `--nextjs`

| Flag | Loads |
|---|---|
| `--nextjs` | `standards/nextjs/SKILL.md` + refs without file patterns + refs matched by the touched files (full shelf if there are no file signals) |
| `--nextjs:all` | `standards/nextjs/SKILL.md` + all refs |
| `--nextjs:app-router` | `standards/nextjs/refs/app-router.md` |
| `--nextjs:pages-router` | `standards/nextjs/refs/pages-router.md` |
| `--nextjs:rendering-and-caching` | `standards/nextjs/refs/rendering-and-caching.md` |
| `--nextjs:security` | `standards/nextjs/refs/security.md` |
| `--nextjs:styling-and-optimization` | `standards/nextjs/refs/styling-and-optimization.md` |
| `--nextjs:testing` | `standards/nextjs/refs/testing.md` |
| `--nextjs:tooling` | `standards/nextjs/refs/tooling.md` |

### `--nodejs`

| Flag | Loads |
|---|---|
| `--nodejs` | `standards/nodejs/SKILL.md` + refs without file patterns + refs matched by the touched files (full shelf if there are no file signals) |
| `--nodejs:all` | `standards/nodejs/SKILL.md` + all refs |
| `--nodejs:api` | `standards/nodejs/refs/api.md` |
| `--nodejs:runtime-safety` | `standards/nodejs/refs/runtime-safety.md` |
| `--nodejs:tooling` | `standards/nodejs/refs/tooling.md` |

### `--react`

| Flag | Loads |
|---|---|
| `--react` | `standards/react/SKILL.md` + refs without file patterns + refs matched by the touched files (full shelf if there are no file signals) |
| `--react:all` | `standards/react/SKILL.md` + all refs |
| `--react:component-patterns` | `standards/react/refs/component-patterns.md` |
| `--react:hooks` | `standards/react/refs/hooks.md` |
| `--react:performance` | `standards/react/refs/performance.md` |
| `--react:security` | `standards/react/refs/security.md` |
| `--react:state-management` | `standards/react/refs/state-management.md` |
| `--react:testing` | `standards/react/refs/testing.md` |
| `--react:tooling` | `standards/react/refs/tooling.md` |

### `--python`

Since v1.12.0. The Python rules are the python stack's own, read in place from `stacks/python/` (there is no `standards/python/`). When the project already holds the setup copy (`.claude/skills/cook-python/`), every `stacks/python/` file is left out and the envelope carries `project_copies: ["python"]`.

| Flag | Loads |
|---|---|
| `--python` | `stacks/python/SKILL.md` + refs matched by the touched files or a `content:` signal in a `.py`/`.pyi` file (full shelf if there are no file signals) |
| `--python:all` | `stacks/python/SKILL.md` + all refs |
| `--python:ai` | `stacks/python/refs/ai.md` |
| `--python:api` | `stacks/python/refs/api.md` |
| `--python:data` | `stacks/python/refs/data.md` |
| `--python:typecheckers` | `stacks/python/refs/typecheckers.md` |

### `--rust`

| Flag | Loads |
|---|---|
| `--rust` | `standards/rust/SKILL.md` + refs matched by a `content:` signal in a touched `.rs` file (full shelf if there are no file signals) |
| `--rust:all` | `standards/rust/SKILL.md` + all refs |
| `--rust:async` | `standards/rust/refs/async.md` |
| `--rust:library-api` | `standards/rust/refs/library-api.md` |
| `--rust:unsafe-ffi` | `standards/rust/refs/unsafe-ffi.md` |

### `--supabase`

| Flag | Loads |
|---|---|
| `--supabase` | `standards/supabase/SKILL.md` + refs without file patterns + refs matched by the touched files (full shelf if there are no file signals) |
| `--supabase:all` | `standards/supabase/SKILL.md` + all refs |
| `--supabase:edge-functions` | `standards/supabase/refs/edge-functions.md` |
| `--supabase:keys-and-clients` | `standards/supabase/refs/keys-and-clients.md` |
| `--supabase:migrations` | `standards/supabase/refs/migrations.md` |
| `--supabase:rls` | `standards/supabase/refs/rls.md` |
| `--supabase:tooling` | `standards/supabase/refs/tooling.md` |

### `--swift`

| Flag | Loads |
|---|---|
| `--swift` | `standards/swift/SKILL.md` + refs without file patterns + refs matched by the touched files (full shelf if there are no file signals) |
| `--swift:all` | `standards/swift/SKILL.md` + all refs |
| `--swift:concurrency` | `standards/swift/refs/concurrency.md` |
| `--swift:interop` | `standards/swift/refs/interop.md` |
| `--swift:testing` | `standards/swift/refs/testing.md` |
| `--swift:tooling` | `standards/swift/refs/tooling.md` |

### `--tauri`

| Flag | Loads |
|---|---|
| `--tauri` | `standards/tauri/SKILL.md` (the shelf has no refs) |
| `--tauri:all` | `standards/tauri/SKILL.md` |

### `--typescript`

| Flag | Loads |
|---|---|
| `--typescript` | `standards/typescript/SKILL.md` + refs without file patterns + refs matched by the touched files (full shelf if there are no file signals) |
| `--typescript:all` | `standards/typescript/SKILL.md` + all refs |
| `--typescript:cypress` | `standards/typescript/refs/cypress.md` |
| `--typescript:security` | `standards/typescript/refs/security.md` |
| `--typescript:testing` | `standards/typescript/refs/testing.md` |
| `--typescript:tooling` | `standards/typescript/refs/tooling.md` |

### `--vue`

| Flag | Loads |
|---|---|
| `--vue` | `standards/vue/SKILL.md` + refs without file patterns + refs matched by the touched files (full shelf if there are no file signals) |
| `--vue:all` | `standards/vue/SKILL.md` + all refs |
| `--vue:state-and-routing` | `standards/vue/refs/state-and-routing.md` |
| `--vue:tooling` | `standards/vue/refs/tooling.md` |
