# cook stack manifest — `stack.json` spec (v1.11.0)

A stack is a small, tool-first package for one kind of project. Each stack lives in `stacks/<name>/`. Its `stack.json` tells a harness what to copy, what to install, which commands check the code, and which files the agent must not edit.

This spec is for any harness that applies a stack: cook's own `scripts/cook_stack.py`, Heph, or another tool. The machine-readable form is `stacks/stack.schema.json` (JSON Schema draft 2020-12). `python3 scripts/check_stacks.py` validates every shipped stack against it and checks that every referenced file exists.

## Words used here

- **Stack folder**: `stacks/<name>/`. Paths in `files[].from`, `floor` and `layer[].base` are relative to it.
- **Part**: one folder of a project that one stack applies to. A single-language repo is one part at the repo root; a mixed repo (for example `frontend/` and `backend/`) has one part per folder. See "Parts in v1.8.0".
- **Part root**: the folder of a part. Paths in `files[].to`, `protectedFiles`, `fileGlobs`, `testFiles`, `e2eFiles` and `detect.files` are relative to it. All commands run with the part root as the working folder.
- **Fresh mode**: the project has no config of its own for a tool. The harness copies the stack file.
- **Layered mode**: the project already has its own config. The harness copies cook's base config to `.cook/<name>/` and adds one line to the project config so it extends cook's base. See `layer`.
- **Piece**: one part of a stack the user can take or leave on its own (type check, lint, tests, security floor...). See "Pieces (v1.9.0)".

All paths use `/`. No path may be absolute or contain `..`.

## Fields

### Identity

| Field | Required | Type | Meaning |
|---|---|---|---|
| `name` | yes | string, `^[a-z][a-z0-9-]*$` | Stack name. Must match the folder name. |
| `version` | yes | string, `X.Y.Z` | Stack version. Config file headers name it as `cook <name> stack <version>`. |
| `language` | no | `"typescript"`, `"python"`, `"go"`, `"rust"` or `"kotlin"` | The ecosystem. It decides the package manager family. Missing means `"typescript"` (web 0.2.0 and earlier had no `language`). `go`, `rust` and `kotlin` stacks install nothing (see "Go stacks", "Rust stacks" and "Kotlin stacks"). |
| `last_reviewed` | no | `YYYY-MM-DD` | When the versions were last checked. |
| `targets` | no | object of strings | Tool versions the stack was built for. Information only. Keys are free. |

### What to copy and install

| Field | Required | Type | Meaning |
|---|---|---|---|
| `files` | yes | array of `{ "from", "to" }` | Files copied into a fresh project. `from` is in the stack folder. `to` is in the part root and may be nested (`.ast-grep/rules/x.yml`). Each `to` is used once. In layered mode a harness does not overwrite a file that already exists; it uses `layer` for it instead, or reports it. |
| `devDependencies` | yes when `language` is `typescript` (not allowed to be required for `python`, `go`, `rust` or `kotlin`) | object `name → version range` | npm dev dependencies, installed with the project's package manager (npm, pnpm, yarn or bun, picked from the lockfile). Python stacks keep their dev tools in the copied `pyproject.toml` instead. |
| `installTools` | no | array of package specs | Packages the security floor needs. Installed in both fresh and layered mode, as dev dependencies, skipped when already present. npm specs (`@ast-grep/cli@~0.51.4`) for `typescript`, PEP 508 specs (`ast-grep-cli>=0.51.2,<0.52`, added with `uv add --dev`) for `python`. |
| `gitignore` | no | array of lines | Lines appended to the project's `.gitignore`. Append only lines that are missing. Never remove or reorder lines. |

### Projects with only JavaScript (`javascript`, web 0.6.0)

Optional. What a harness uses instead when a project that fits the stack has no TypeScript code. Everything the block does not name stays the same.

| Field | Required | Type | Meaning |
|---|---|---|---|
| `javascript.files` | yes (inside `javascript`) | array of `{ "from", "to" }` | Replaces `files`, with the same rules. |
| `javascript.testFiles` | yes (inside `javascript`) | array of globs | Replaces `testFiles`. |
| `javascript.e2eFiles` | no | array of globs | Replaces `e2eFiles`. |
| `javascript.without` | no | array of names | `devDependencies` to leave out. |

- **There is no type check.** The harness leaves out `commands.typecheck` and copies no `tsconfig.json`. ESLint reports unused names and switch fall-through instead. Rules that need types, such as a missing `await`, are off.
- **The harness decides which kind a project is.** A `typescript` package is not a sign of TypeScript code: `typescript-eslint` needs it in both kinds.
- **A project config counts under any extension.** If the project has its own `vitest.config.ts`, do not add `vitest.config.js` beside it.
- `pieces` lists the TypeScript files only. A JavaScript file belongs to the piece of its TypeScript counterpart.
- `layer` has no JavaScript form yet, and cook's own `scripts/cook_stack.py` does not use this block yet.

### Detection

`detect` tells a harness whether a folder looks like a project of this stack.

| Field | Required | Type | Meaning |
|---|---|---|---|
| `detect.files` | yes (inside `detect`) | array of globs | Matched against the part root only, not subfolders. At least one glob must match a file. |
| `detect.packageDeps` | no | array of names | If present, at least one name must be a dependency of the part. For `typescript`: `dependencies`, `devDependencies` or `peerDependencies` in `package.json`. For `python`: `[project].dependencies` or any `[dependency-groups]` list in `pyproject.toml`. |
| `detect.weight` | no | integer ≥ 0, default 0 | Breaks ties. When several stacks match, the highest weight wins. Equal top weights mean the match is ambiguous: the harness asks the user. |

A stack matches when the `files` condition holds and, if given, the `packageDeps` condition holds. No match means the harness asks the user.

### Protection and hooks

| Field | Required | Type | Meaning |
|---|---|---|---|
| `protectedFiles` | no | array of globs | Files the agent must not edit directly. A harness blocks direct edits to them. Package-manager commands (`uv add`, `npm i -D`) still may change them. Every stack also protects `.cook/**` implicitly; it is not listed. |
| `fileGlobs` | no | array of globs | Which edited files trigger `lintFile` and `floorFile`. A harness copies this into its lock file. |
| `testFiles` | no | array of globs | Where tests live. |
| `e2eFiles` | no | array of globs | Where end-to-end (real browser) tests live. No file may match both `testFiles` and `e2eFiles`. Needs `commands.e2e`. |

Globs use `*` (any characters except `/`), `**` (any number of folders) and `?`. A glob with no `/` matches a file name in the part root, for example `tsconfig*.json`.

### Layering (`layer`)

Each entry says how to make one existing project config extend cook's base config.

| Field | Required | Type | Meaning |
|---|---|---|---|
| `file` | yes | glob | The project config to extend, in the part root (`eslint.config.*`). |
| `kind` | yes | string | How to insert the extend. See the kinds below. |
| `base` | yes | path | cook's base config, inside `stacks/<name>/layer/`. It is copied to `.cook/<name>/<base>`. |

Kinds in v1.7.0:

- `tsconfig-extends`: add `.cook/<name>/<base>` to the `extends` of the project `tsconfig.json`. Project settings win.
- `eslint-flat-spread`: import `.cook/<name>/<base>` in the project's ESLint flat config and spread it first in the exported array. Project entries win.
- `ruff-extend`: set `extend = ".cook/<name>/<base>"` in the project's Ruff config (`[tool.ruff]` in `pyproject.toml`). Project settings win.

Added in v1.24.0:

- `cargo-lints`: append `<base>` (the `[lints.*]` tables) to the end of `Cargo.toml`. In a workspace the tables go into the root as `[workspace.lints.*]`, and each crate gets `[lints]` with `workspace = true`. Nothing is copied to `.cook/`. See "Rust stacks".

A harness that does not know a `kind` skips that entry and reports it. It never rewrites the project file in another way. Layering inserts one line or one small block, records the exact text, and can remove it again.

### Security floor (`floor`)

The floor is a small set of ast-grep rules that the project cannot loosen.

| Field | Required | Type | Meaning |
|---|---|---|---|
| `floor.config` | yes (inside `floor`) | path | The ast-grep `sgconfig.yml`, in the stack folder (`floor/sgconfig.yml`). |
| `floor.rules` | yes (inside `floor`) | path | The rules folder, in the stack folder (`floor/rules/`). |

- The floor is copied to `.cook/<name>/`, keeping its path: `floor/sgconfig.yml` becomes `.cook/<name>/floor/sgconfig.yml`.
- It is installed in both fresh and layered mode.
- It is protected through `.cook/**`, so the project cannot edit it.
- When `floor` is present, `commands.floor` and `commands.floorFile` are required and must point at `.cook/<name>/<floor.config>`.

**Rules built from the code (`floor.candidates`, v1.11.0).** Optional path to a folder with two subfolders, `rules/` and `when/`. Each `rules/<stem>.yml` is a floor rule that stays out of a project until its code shows the risk area. `when/<stem>.yml` is its trigger: an ast-grep rule with id `<stem>-when`, usually an import (`html/template`, a JWT or CORS library, an ORM).

- A harness scans the part once, read-only, with both folders. A candidate whose trigger or rule matches is copied into `.cook/<name>/<floor.rules>` next to the base rules, so it is one more `floor.<stem>` row the user can switch off, like any floor rule.
- The table row says why it is there: the matching line, or the import with "no match yet".
- Once added, a candidate stays on `update`, even if the code no longer uses the area; an off one stays off.
- A candidate file name must not repeat a base rule. `check_stacks.py` checks that every rule has a trigger.

### Commands (`commands`)

An object of shell command strings. Required: `typecheck`, `lint`, `lintFile`, `test`. Other keys are allowed; the ones below have fixed meanings.

| Key | Required | Meaning |
|---|---|---|
| `install` | no | Install from the lockfile (`uv sync --locked`). For `typescript` stacks the harness uses the package manager's own install. |
| `typecheck` | yes | Type-check the whole part. |
| `lint` | yes | Lint the whole part. |
| `lintFile` | yes | Lint one file. Must contain `{file}`. |
| `floor` | with `floor` | Run the security floor on the whole part. |
| `floorFile` | with `floor` | Run the security floor on one file. Must contain `{file}`. |
| `test` | yes | Run the tests. |
| `coverage` | no | Run the tests with the coverage gate. |
| `e2e` | with `e2eFiles` | Run the end-to-end tests. It starts the app itself. Exit 0 when there are no end-to-end tests yet, so a harness that requires one must check for the file itself. `e2eFiles` and `e2e` hold only with the stack's own browser test config. If the project keeps its own, it may look in another folder, and `e2e` then exits 0 without running the files: check with `playwright test --list`. To run one tagged test, escape the brackets (`-g '\[TAG\]'`) and do not add `-g` to `e2e`, where a tag that matches nothing exits 0. |
| `e2eSetup` | no | One-time setup for `e2e` on a machine, such as a browser download. Needs the network. A harness shows it to the user and does not run it unasked. |
| `testByTag` | no | Run the tests for one acceptance criterion. Must contain `{tag}`; may contain `{file}`. |
| `audit` | no | Check dependencies for known vulnerabilities. May need the network. |

Rules for every command:

- **Working folder** is the part root.
- **`{file}`** is replaced with the path of one file, relative to the part root, shell-quoted.
- **`{tag}`** is replaced with a criterion id, shell-quoted where it stands alone.
- **Exit code 0** means clean. **Any other exit code** means findings or failure. One exception: `testByTag` exit 5 means "no test has this tag" (pytest's no-tests code).
- **Tool lookup**: for `typescript` stacks, `node_modules/.bin` of the part root is put first on `PATH`, so bare names (`eslint`, `tsc`, `ast-grep`) resolve to the project's own copies. `python` stacks run tools through `uv run`. `go` stacks run `go`, `golangci-lint` and `ast-grep` from `PATH`, `rust` stacks run `cargo`, `rustfmt` and `ast-grep` from `PATH`, and `kotlin` stacks run the project's `./gradlew` (or `gradle`), `ktlint` and `ast-grep`.
- **Warnings**: web `lint` uses `--max-warnings 0`, so warnings also give a non-zero exit. A hook that only warns should still tell warnings and errors apart when it reports.
- A harness may resolve commands differently per project (for example extra `--config` flags in layered mode). It records the resolved commands in its lock file and runs those.

## Go stacks (v1.11.0)

A `go` stack differs from the others in three ways.

- **It installs nothing.** `go.mod` and `go.sum` belong to the project, and cook never adds a dependency to them. `go`, `golangci-lint` and `ast-grep` must already be on `PATH`. `targets.go`, `targets.golangci-lint` and `targets.ast-grep` are version ranges (`>=1.26`); a harness checks each tool before it changes anything and stops with an install hint when one is missing or too old. golangci-lint must also be at least as new as the Go version in `go.mod`, or it refuses to run.
- **Its lint config is never layered.** golangci-lint reads exactly one config file per run and cannot extend another. A project with no `.golangci.*` gets the stack's copy. A project with its own keeps it; the harness lists the linters cook turns on that the project leaves off, and the user adds them by hand. `go vet`, the security floor and `go test` run either way.
- **`audit` needs the network.** It runs govulncheck, which asks vuln.go.dev about the project's modules (module paths only). Offline, point it at a local copy with `-db file://<dir>`.

`lintFile` runs golangci-lint on the edited file's package (`./$(dirname {file})`): golangci-lint checks packages, not single files. A file that a `//go:build` tag or a name such as `x_windows.go` leaves out of the build passes every Go check unread, so the after-edit hook says so, once per file and session. It stays quiet when the project's golangci-lint config sets `build-tags`.

## Rust stacks (v1.24.0)

A `rust` stack also installs nothing. `rustc`, Clippy, rustfmt and `ast-grep` must be on `PATH`; `cargo-deny` is optional, and only `audit` uses it. A harness runs the version checks in the project folder, because `rust-toolchain.toml` can pick another version there, and with `RUSTUP_AUTO_INSTALL=0`, so that asking never downloads one.

- **Lints live in `Cargo.toml`, which belongs to the project.** The harness adds cook's tables only when no lint table exists and the project has at most 1,000 lines of Rust. Otherwise it leaves the file alone and says so. A project's own table is kept, and lints it sets to `allow` are listed as looser than cook. Once added, the tables stay through updates.
- **`Cargo.toml` is not in `protectedFiles`**, because an agent needs it for normal work. The before-edit hook compares its lint tables before and after the edit, and denies a change to them.
- **`lint` uses `-- -D warnings`.** Cargo's newer `build.warnings` setting is ignored without a message before Rust 1.97, so the check would pass with findings.
- **`lintFile` reads the file from standard input.** Given a path, rustfmt also checks the file's child modules. On standard input it exits 0 even when the file is not formatted, so the command fails when rustfmt prints a name. `{edition}` is replaced with the edition of the crate that holds the file.
- **`typecheck` is skipped when `lint` runs**: Clippy compiles the same code.
- **A benchmark that needs nightly Rust** stops a whole Clippy run, so benchmarks are left out of `lint` in a project that has one.
- **`lint` and `test` run the project's build scripts and macros.** Do not set the stack up in a repository you do not trust.
- **A file that no `mod` line includes, or that `#[cfg(...)]` leaves out, is not checked by Clippy.** Formatting and the floor still read it.

## Kotlin stacks (v1.25.0)

A `kotlin` stack covers Android apps and other Gradle projects (servers, libraries, tools) that have Kotlin code. It installs nothing and changes no build file. A Gradle project with only Java code gets a custom stack.

- **Tools.** Java (from `JAVA_HOME`, then `PATH`), `./gradlew` or `gradle`, and `ast-grep` are needed; `ktlint` is optional. A harness tests `ktlint` on a correct snippet: the Mac program of ktlint 2.0.0 that needs no Java prints its version and then crashes on every file.
- **Commands depend on the project.** An Android project runs `lint` and no `typecheck`, because Android Lint compiles the code. Others run `testClasses`, or `jvmTestClasses` and `allTests` in a multiplatform project. `ktlintCheck`, `ktfmtCheck`, `spotlessCheck` and `detektMain` join `lint` when the build has the plugin. A harness tries them once and leaves out a task the build does not have.
- **`detektMain`, not `detekt`.** Plain `detekt` skips every rule that needs type information, and passes without a message. A multiplatform project uses `detektJvmMain` (detekt 1) or `detektMainJvm` (detekt 2). detekt 1 has no such task on Android Gradle Plugin 9, so detekt is left out there.
- **`lintFile` runs ktlint only in a new project (at most 1,000 lines of Kotlin), or where `.editorconfig` has `ktlint_` settings**, and never beside a Gradle formatter plugin, which pins its own version.
- **One Gradle run at a time.** Two runs in one project wait for each other, so the end-of-turn hook joins `typecheck` and `lint` into one run with `--continue`.
- **Android Lint prints only its first problem.** The hook reads the rest from the text report that the output names.
- **A run that checked nothing is reported as skipped, not as a finding**: no Java, the wrong Java version, no Android SDK, a library that could not be downloaded, or a ktlint crash.
- **A command that setup could not try is kept**, with a note. Setup works offline, so a fresh clone has no libraries yet.
- **`build.gradle.kts` and `libs.versions.toml` are not in `protectedFiles`**, because an agent needs them for normal work. The after-edit hook reports an edit that makes the build ignore problems, and new `@Suppress` or `@SuppressLint` without a reason.
- **Every Gradle command runs the project's build scripts.** Do not set the stack up in a repository you do not trust.

## Pieces (v1.9.0)

A stack is a list of pieces. Each piece is one row in the setup table and one choice for the user: take it, keep their own tool, or turn it off. `pieces` says what each piece owns, so a harness can install only the pieces the user chose.

```json
"pieces": {
  "types":    { "label": "ty (strict)", "packages": ["ty"], "commands": ["typecheck"], "needs": ["packages"] },
  "lint":     { "files": ["sgconfig.yml"], "layer": ["pyproject.toml"], "packages": ["ruff", "ast-grep-cli"],
                "commands": ["lint", "lintFile"], "needs": ["packages"] },
  "floor":    { "rules": "floor/rules/", "installTools": ["ast-grep-cli>=0.51.2,<0.52"],
                "commands": ["floor", "floorFile"], "needs": [] },
  "packages": { "files": ["pyproject.toml"], "commands": ["install", "audit"], "needs": [] }
}
```

Piece ids in a stack manifest: `types`, `lint`, `format`, `tests`, `floor`, `packages`, `skill`. Every field of a piece is optional.

| Field | Meaning |
|---|---|
| `label` | Short name of what cook installs for this piece, shown in the table ("ty (strict)"). |
| `note` | One line for pieces that install nothing themselves (for example `format` when the stack ships no formatter). |
| `files` | `files[].to` entries this piece copies. |
| `layer` | `layer[].file` entries this piece layers. |
| `packages` | Package names this piece brings: `devDependencies` keys for `typescript`; for `python`, the names in the `dev` group of the stack's `pyproject.toml` (normalised: lower case, `_` and `.` read as `-`). |
| `installTools` | `installTools` entries this piece needs. |
| `commands` | `commands` keys this piece runs. |
| `needs` | Other pieces of this stack it cannot work without. If the user turns one of them off, this piece goes off too, and the table says why. |
| `rules` | `floor` piece only: the floor rules folder (equals `floor.rules`). Each rule file is its own choice, `floor.<file name without .yml>`. |

Rules (`check_stacks.py` enforces them):

- Every `files[].to`, `layer[].file`, package, `installTools` entry and `commands` key belongs to **exactly one** piece, and a piece lists nothing the manifest does not have.
- `needs` names pieces of the same stack, never the piece itself, and never goes round in a circle.
- A stack with a `floor` has a `floor` piece whose `rules` equals `floor.rules`. The floor needs no other piece, so no dependency can switch it off: only the user can, one rule at a time.
- `pieces` is optional in the schema (a stack from another source may not have it yet), but every stack shipped in cook's `stacks/` folder must have it.

`packages` is the install step itself (the package manager run, plus the copied `pyproject.toml` for Python). `gitignore`, `protectedFiles`, `fileGlobs`, `testFiles` and `e2eFiles` are not owned by a piece: the harness's own `gitignore` and `hook.*` choices cover them.

Pieces that are not in `stack.json` because they are the harness's, not the stack's: `gitignore`, `hook.pre`, `guard.configs`, `hook.post`, `hook.stop`, `packages.swap` (the TypeScript 6 alias for ESLint), `release`.

## Parts in v1.8.0

A repo can hold several projects side by side, each in its own folder: a React `frontend/` and a Go `backend/`, or packages in a monorepo. Each such folder is a **part**, and each part gets its own stack.

### Finding parts

A harness looks in a fixed, shallow set of folders (F3):

- the repo root;
- each top-level folder;
- each folder inside `apps/`, `packages/` and `services/`.

It skips `node_modules`, `.git`, `.venv`, `venv`, `vendor`, `dist`, `build`, `target`, `.cook` and every hidden folder.

A folder is a part when it holds its own project file: `package.json`, `go.mod`, `pyproject.toml` or `Cargo.toml`. `setup.py` and `requirements*.txt` count only at the repo root: below it they are usually helpers (for example a `docs/requirements.txt` for a docs build), not a separate project.

A **workspace root** (a `package.json` with `workspaces`, a `pnpm-workspace.yaml`, a `go.work`, or a `Cargo.toml` with `[workspace]`) is not a part when any part sits under it. Its members are the parts. A workspace root with no members in the folders above stays a part.

A repo with no project file anywhere is one part at the root, so file-based detection (for example Python's `*.py`) still gets a chance.

### Choosing a stack per part

- A shipped cook stack whose `detect` matches the part root is used (`source: "cook"`).
- No shipped stack matches: cook builds a custom stack for that part from what the folder already uses (`source: "custom"`, see "Custom stacks").
- Nothing usable is found: the part is skipped and reported ("backend/: no checks found"). Nothing is guessed (F1).

A repo with exactly one part at `.` that a cook stack matches is set up exactly as in v1.7.0.

### Project manifests with `parts`

A manifest with a top-level `parts` array describes a project, not a stack. It splits a repo into folders, each with its own stack.

```json
{
  "name": "shop",
  "parts": [
    { "root": "frontend", "stack": "web", "source": "cook" },
    { "root": "backend", "stack": "custom-backend", "source": "custom" }
  ]
}
```

| Field | Required | Meaning |
|---|---|---|
| `name` | no | Project name. Information only. |
| `parts` | yes | At least one part. Each `root` appears once. |
| `parts[].root` | yes | Folder relative to the repo root. `.` means the repo root. |
| `parts[].stack` | yes | Stack name. |
| `parts[].source` | no, default `cook` | `cook`: a stack shipped in cook's `stacks/` folder (the validator checks it exists). `custom`: a stack cook built for this repo only, stored at `.cook/stacks/<slug>/stack.json`. |

A project manifest has no stack fields. A stack manifest has no `parts`. A missing `parts` means one part at the repo root with `source: "cook"`.

## Custom stacks

A custom stack is a stack cook builds for one part of one repo, from the checks that part already uses. It gives the agent automatic checks while it works. It carries **no cook rules and no security floor** for that language, and it adds no config files, so layering does not apply to it.

### Where it lives

- One file per part: `.cook/stacks/<slug>/stack.json` at the repo root. `<slug>` is the part root with `/` replaced by `-`; the root part is `root`.
- Nothing is written inside the part folder and nothing is installed.
- It belongs to the repo it was built in (E4). It records that repo's `repoId`. A harness refuses to run a custom stack whose `repoId` does not match the repo it finds it in, and never exports, shares or reads a custom stack from outside the repo.
- Custom stacks never ship in cook's `stacks/` folder.

### How it is built

1. **Detect.** Read what the part folder already has, in this order per command slot:
   - project task runners: `Makefile` / `Taskfile.yml` targets and `package.json` scripts named `lint`, `typecheck` / `type-check` / `check-types` / `vet`, `test` (scripts run with the part's package manager, picked from its lockfile, then the repo root's);
   - then toolchain defaults implied by the project files: `go.mod` → `go build -o /dev/null ./...` (no binary left behind), `go vet ./...`, a `gofmt` check (skipping `vendor/`, `testdata/`, hidden and `_` folders, as `./...` does), `go test ./...`; `.golangci.*` → `golangci-lint run`; `Cargo.toml` → `cargo check`, `cargo clippy -- -D warnings`, `cargo test`; `pyproject.toml` `[tool.ruff]` / `[tool.mypy]` / `[tool.pyright]` / `[tool.pytest…]`; `package.json` with `eslint` (and an ESLint config) → `eslint .`, with `typescript` (and a `tsconfig.json`) → `tsc --noEmit`.
   - `lintFile` comes only from tools that accept one file (ESLint, Ruff, `gofmt` plus `go vet` on the file's package — both always run and both are reported — `rustfmt --check`), never from make or npm scripts.
2. **Prove.** Run each detected command once, in the part root, with the same tool lookup the hooks use. Per slot, the first command that works is kept:
   - exit 0 → kept, proof `passed`;
   - a non-zero exit with output that is not a "broken" sign → kept, proof `findings` (the tool works and found problems in the code);
   - **dropped**, with a one-line reason: exit 126/127, a time-out, "command not found", a missing make target / npm script / task, a program make or npm could not start (`make: X: No such file or directory`, `Command not found`, `spawn X ENOENT`), a Go, Rust or Java toolchain, Go modules, crates or Gradle libraries and plugins that would have to be downloaded, a Gradle build file that does not load, no files to check ("no Go files", "matched no packages"), a tool that cannot load its own config, or a non-zero exit with no output at all. `lintFile` is tried on one existing file of the part; with no such file it is dropped.
   - `test` is never run (hooks never run tests). It is kept if detected, with proof `not-run`.
   - Proof never uses the network and keeps tool caches out of the project: Go runs with `GOTOOLCHAIN=local`, `GOPROXY=off` and `GOFLAGS=-mod=readonly` (a `go` line newer than the installed Go is then dropped as "needs go X"), Cargo runs with `CARGO_NET_OFFLINE=true` and `RUSTUP_AUTO_INSTALL=0`, and `CARGO_TARGET_DIR`, `MYPY_CACHE_DIR`, `RUFF_CACHE_DIR` point at a temporary folder deleted afterwards. These settings apply to the proof runs only: the saved commands, and the hooks that run them, use the project's normal environment.
   - Anything new the proof runs leave in the part (its top-level entries and the files git lists as untracked or ignored, compared before and after) is reported as `leftovers` so setup can show it. cook never deletes project files. `leftovers` is a report, not a field of the stack file.
3. **Skip.** When none of `typecheck`, `lint`, `lintFile` survives, the part is skipped and reported (F1). Nothing is filled in.

The user sees the kept commands with their proof, and every dropped command with its reason, before anything is written.

### Fields

```json
{
  "name": "custom-backend",
  "version": "1",
  "source": "custom",
  "repoId": "git:0123456789abcdef",
  "partRoot": "backend",
  "language": "go",
  "kind": "go",
  "detectedFrom": ["go.mod", ".golangci.yml", "Makefile:lint"],
  "commands": { "typecheck": "go build -o /dev/null ./...", "lint": "make lint", "lintFile": "… {file} …", "test": "go test ./..." },
  "fileGlobs": ["**/*.go"],
  "protectedFiles": [".golangci.yml"],
  "proof": { "typecheck": "passed", "lint": "findings", "lintFile": "passed", "test": "not-run" },
  "dropped": [{ "slot": "typecheck", "command": "npm run typecheck", "reason": "exit 127: command not found" }]
}
```

| Field | Required | Meaning |
|---|---|---|
| `name` | yes | `custom-<slug>`, lower case. |
| `version` | yes | Format version of the custom manifest, a whole number as a string. Now `"1"`. |
| `source` | yes | Always `"custom"`. |
| `repoId` | yes | The repo it was built in: `git:<16 hex>` from the repo's root commits, or `path:<16 hex>` from its folder when there is no git history. |
| `partRoot` | yes | The part folder, relative to the repo root. `.` is the root. |
| `language` | yes | Free text: `go`, `rust`, `typescript`, `javascript`, `python`, `unknown`. Information only. |
| `kind` | no (v1.9.0) | The part kind cook detected: `web`, `python`, `go`, `rust`, `node`, `flutter`, `dart`, `swift`, `android`, `jvm` (a Gradle project that is not Android), `react-native` or `unknown`. |
| `detectedFrom` | no | Which files or targets the commands came from (`go.mod`, `Makefile:lint`, `package.json:typecheck`). |
| `commands` | yes | Only the slots `typecheck`, `lint`, `lintFile` (must contain `{file}`), `format` (v1.9.0) and `test`. Every slot is optional, but at least one of `typecheck`, `lint`, `lintFile` must be present. No `floor`, `floorFile` or other keys. Same rules as stack commands (working folder, `{file}`, exit codes). `format` is a check-only form (`dart format --output=none --set-exit-if-changed .`, `prettier --check .`); it runs at the end of a turn and never fixes files. |
| `other` | no (v1.9.0) | Commands the user typed in the custom menu ("Other"), by slot: `{ "lint": { "command": "biome check .", "file": "biome check {file}" } }`. `file` must contain `{file}`; it becomes `lintFile`. Each slot here is also in `commands` and was proven like any other command. cook cannot read these tools' settings, so switched-off security rules in them are not flagged. |
| `issues` | no (v1.9.0) | Issues each check found in the existing code: `{ "lint": { "total": 214, "byRule": { "S608": 3 }, "source": "proof" } }`. `source` is `proof` (the dry-run proof), `apply` (after install) or `none`. |
| `fileGlobs` | yes | Which edited files trigger `lintFile`. When `lintFile` is present it is the file types that tool accepts. |
| `protectedFiles` | no | The lint and type-check configs the kept tools read. The agent may not edit them (the project's own linter config is protected, as for shipped stacks). |
| `proof` | yes | One entry per command: `passed` or `findings` for checks (including `format`), `not-run` for `test`. |
| `dropped` | no | Commands detected but not kept: `slot` (`typecheck`, `lint`, `lintFile`, `format` or `test`), `command`, `reason`. |

A custom stack has no `files`, `devDependencies`, `installTools`, `layer`, `floor` or `gitignore`. `python3 scripts/check_stacks.py --custom PATH` validates one custom manifest.

### When cook later ships a stack for a custom part

A harness may mention that a shipped stack now matches a custom part and show how to switch. It never switches by itself (F2).

## Shell scripts (an add-on, not a stack)

Scripts have no project file and usually live inside another project, so they are not a part and have no `stack.json`. `scripts/cook_shell.py on` writes `.cook/shell.json` (`version`, `cookVersion`, `off`, `createdSettings`) and adds cook's `PreToolUse` and `PostToolUse` hooks. It works beside any stack, or with none.

- After each edit of a script, found by extension or first line, it runs ShellCheck, cook's own rules (`kits/shell/rules/`, read from the installed cook, never copied) and `shfmt -d`. shfmt runs only where `.editorconfig` sets indentation for scripts.
- Only problems that are not in the last commit stop the agent. Older ones are counted.
- `.shellcheckrc` is protected. The project's own settings always apply.
- A missing tool, a time-out, a zsh or fish script, or a script over 4,000 lines (checked without data-flow analysis) is reported, never passed over.
- `update` keeps the add-on. `remove` takes it out with everything else; `cook_shell.py off` removes it alone.
- It installs nothing. It needs `shellcheck` and `ast-grep` on `PATH`; `shfmt` is optional.

## Versioning

- Adding an optional field is not a breaking change. A harness ignores fields it does not know.
- Changing a stack's configs or rules bumps its `version` and the header of each config file.
- The schema itself rejects unknown top-level fields in a stack manifest, so typos fail in cook's own checks.
