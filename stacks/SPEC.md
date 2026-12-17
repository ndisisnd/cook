# cook stack manifest — `stack.json` spec (v1.7.0)

A stack is a small, tool-first package for one kind of project. Each stack lives in `stacks/<name>/`. Its `stack.json` tells a harness what to copy, what to install, which commands check the code, and which files the agent must not edit.

This spec is for any harness that applies a stack: cook's own `scripts/cook_stack.py`, Heph, or another tool. The machine-readable form is `stacks/stack.schema.json` (JSON Schema draft 2020-12). `python3 scripts/check_stacks.py` validates every shipped stack against it and checks that every referenced file exists.

## Words used here

- **Stack folder**: `stacks/<name>/`. Paths in `files[].from`, `floor` and `layer[].base` are relative to it.
- **Part**: one folder of a project that one stack applies to. v1.7.0 projects have exactly one part, at the repo root.
- **Part root**: the folder of a part. Paths in `files[].to`, `protectedFiles`, `fileGlobs`, `testFiles` and `detect.files` are relative to it. All commands run with the part root as the working folder.
- **Fresh mode**: the project has no config of its own for a tool. The harness copies the stack file.
- **Layered mode**: the project already has its own config. The harness copies cook's base config to `.cook/<name>/` and adds one line to the project config so it extends cook's base. See `layer`.

All paths use `/`. No path may be absolute or contain `..`.

## Fields

### Identity

| Field | Required | Type | Meaning |
|---|---|---|---|
| `name` | yes | string, `^[a-z][a-z0-9-]*$` | Stack name. Must match the folder name. |
| `version` | yes | string, `X.Y.Z` | Stack version. Config file headers name it as `cook <name> stack <version>`. |
| `language` | no | `"typescript"` or `"python"` | The ecosystem. It decides the package manager family. Missing means `"typescript"` (web 0.2.0 and earlier had no `language`). |
| `last_reviewed` | no | `YYYY-MM-DD` | When the versions were last checked. |
| `targets` | no | object of strings | Tool versions the stack was built for. Information only. Keys are free. |

### What to copy and install

| Field | Required | Type | Meaning |
|---|---|---|---|
| `files` | yes | array of `{ "from", "to" }` | Files copied into a fresh project. `from` is in the stack folder. `to` is in the part root and may be nested (`.ast-grep/rules/x.yml`). Each `to` is used once. In layered mode a harness does not overwrite a file that already exists; it uses `layer` for it instead, or reports it. |
| `devDependencies` | yes when `language` is `typescript` | object `name → version range` | npm dev dependencies, installed with the project's package manager (npm, pnpm, yarn or bun, picked from the lockfile). Python stacks keep their dev tools in the copied `pyproject.toml` instead. |
| `installTools` | no | array of package specs | Packages the security floor needs. Installed in both fresh and layered mode, as dev dependencies, skipped when already present. npm specs (`@ast-grep/cli@~0.51.4`) for `typescript`, PEP 508 specs (`ast-grep-cli>=0.51.2,<0.52`, added with `uv add --dev`) for `python`. |
| `gitignore` | no | array of lines | Lines appended to the project's `.gitignore`. Append only lines that are missing. Never remove or reorder lines. |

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
| `testByTag` | no | Run the tests for one acceptance criterion. Must contain `{tag}`; may contain `{file}`. |
| `audit` | no | Check dependencies for known vulnerabilities. May need the network. |

Rules for every command:

- **Working folder** is the part root.
- **`{file}`** is replaced with the path of one file, relative to the part root, shell-quoted.
- **`{tag}`** is replaced with a criterion id, shell-quoted where it stands alone.
- **Exit code 0** means clean. **Any other exit code** means findings or failure. One exception: `testByTag` exit 5 means "no test has this tag" (pytest's no-tests code).
- **Tool lookup**: for `typescript` stacks, `node_modules/.bin` of the part root is put first on `PATH`, so bare names (`eslint`, `tsc`, `ast-grep`) resolve to the project's own copies. `python` stacks run tools through `uv run`.
- **Warnings**: web `lint` uses `--max-warnings 0`, so warnings also give a non-zero exit. A hook that only warns should still tell warnings and errors apart when it reports.
- A harness may resolve commands differently per project (for example extra `--config` flags in layered mode). It records the resolved commands in its lock file and runs those.

## Project manifests with `parts` (reserved for v1.8.0)

A manifest with a top-level `parts` array describes a project, not a stack. It splits a repo into folders, each with its own stack. v1.7.0 accepts the shape and validates it, but sets up only the part at the repo root.

```json
{
  "name": "shop",
  "parts": [
    { "root": "frontend", "stack": "web", "source": "cook" },
    { "root": "backend", "stack": "go-api", "source": "custom" }
  ]
}
```

| Field | Required | Meaning |
|---|---|---|
| `name` | no | Project name. Information only. |
| `parts` | yes | At least one part. Each `root` appears once. |
| `parts[].root` | yes | Folder relative to the repo root. `.` means the repo root. |
| `parts[].stack` | yes | Stack name. |
| `parts[].source` | no, default `cook` | `cook`: a stack shipped in cook's `stacks/` folder (the validator checks it exists). `custom`: a stack cook built for this repo only, from its codebase; v1.8.0 defines where it lives. |

A project manifest has no stack fields. A stack manifest has no `parts`. A missing `parts` means one part at the repo root with `source: "cook"`.

## Versioning

- Adding an optional field is not a breaking change. A harness ignores fields it does not know.
- Changing a stack's configs or rules bumps its `version` and the header of each config file.
- The schema itself rejects unknown top-level fields in a stack manifest, so typos fail in cook's own checks.
