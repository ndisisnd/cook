---
last_reviewed: 2026-12-23
---
# Type checkers (mypy, pyright, basedpyright)
Read when the project configures one of these: `mypy.ini`, `.mypy.ini`, `[tool.mypy]`, `[mypy]` in `setup.cfg`, `pyrightconfig.json`, `[tool.pyright]` or `[tool.basedpyright]`. The same comment or setting can mean something different in each checker, so find out which one the project runs first.

## Critical — Ignores that hide more than you meant

- **Write each ignore in the syntax of the checker that reported the error.** Put it on the line that fails, and name the exact code from the error message.

  | Checker | Write | What goes wrong otherwise |
  |---|---|---|
  | mypy | `# type: ignore[assignment]  # reason` | Without a code, it hides every mypy error on the line. |
  | pyright | `# pyright: ignore[reportAssignmentType]  # reason` | `# type: ignore[code]` hides every error on the line, whatever the code says. |
  | basedpyright | `# pyright: ignore[reportAssignmentType]  # reason` | `# type: ignore` does nothing by default, so the error stays. |

  Do not turn on `enableTypeIgnoreComments` in basedpyright to make old comments work; rewrite the comments.
- **If the project runs both mypy and pyright, satisfy both.** When both need an ignore on one line, give each its own. On mypy 2.5+, `# mypy: ignore[assignment]` is read by mypy alone, so it cannot silence pyright by accident. Older versions of mypy do not support that form.
- **Do not add `cast` or `Any` to make an error go away.** `Any` switches checking off wherever the value goes next, and `cast` makes the checker believe you without any check at runtime. Narrow the value with `isinstance` or a `None` check, or correct the annotation that is wrong.
- **Never regenerate a basedpyright baseline to hide an error you introduced.** `basedpyright --writebaseline` records every current error as accepted, including yours. Fix the new error instead. Regenerate only when an old, already accepted error resurfaces after code moved, or when the user asks to turn on a new rule and baseline what it finds.

## Critical — Config that reaches further than it looks

- **Never put `strict = true` in a mypy per-module section.** mypy accepts it there, but turns strict mode on for every module, not only the one named. Set single flags in the section instead, starting with `disallow_untyped_defs` and `check_untyped_defs`:

  ```toml
  [[tool.mypy.overrides]]
  module = ["shop.billing.*"]
  disallow_untyped_defs = true
  check_untyped_defs = true
  ```

  The other way round also works: set `strict = true` globally, and relax single flags for legacy modules.
- **Fix a missing stub or import for that one package, never with a global ignore.** In mypy, first upgrade the library, because newer versions often ship their own types, or add its stub package as a dev dependency. Only if neither exists, set `ignore_missing_imports = true` in a section named after the *imported* package (`module = ["foobar.*"]`), not after your own module. A global setting turns every unresolved import into `Any`, including misspelt ones. On mypy 2.0+ it also covers a few packages that mypy used to report regardless.
- **In pyright, check the environment before you silence an unresolved import.** pyright looks for packages in the Python environment it is configured to use. Run it through the project's own command, or check `venvPath` and `venv`.

## Major — Working with the project's checker

- **Use the checker the project already configures.** Do not add a second one, swap it for another, or change its strictness unless the user asks.
- **Do not read a clean mypy run as proof for functions without annotations.** By default, mypy skips the body of a function that has no type annotations; pyright checks it. Annotate the functions you write or change, so that mypy checks them.
- **On mypy 2.0+, do not pass a `bytearray` or `memoryview` where `bytes` is expected.** mypy now rejects it by default. Convert with `bytes(value)`, or widen the parameter to `bytes | bytearray | memoryview` (or `collections.abc.Buffer`) if the function really accepts all of them. Do not turn off `strict_bytes`.
- **On mypy 2.0+, fix new "need type annotation" errors where the variable is created.** `local_partial_types` is now on by default, so mypy no longer infers the type of an empty container or a `None` placeholder at module or class level from an assignment in another scope. Do not switch the option off: mypy plans to remove that choice.
- **Edit the pyright config that is in force.** When both files exist, `pyrightconfig.json` wins over `[tool.pyright]` in `pyproject.toml`, so an edit to the second has no effect.
- **To make part of a pyright project stricter when asked, do it by path or by file.** Add the path to the `strict` list in the config, or put `# pyright: strict` at the top of the file. Leave the global `typeCheckingMode` alone.
