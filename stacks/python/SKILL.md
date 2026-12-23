---
name: cook-python
description: Python rules for writing, reviewing and testing code. Where the cook python stack is installed, its config also enforces the mechanical ones.
targets: "Python 3.15 (floor 3.14) · uv 0.13 · Ruff 0.17 · ty 1.x · ast-grep 0.51 · pytest 9"
last_reviewed: 2026-12-23
---
# Python
Run the project's lint, type-check and test commands (cook stack: `typecheck`, `lint`, `test`) and fix the code they flag. Never loosen lint, type or test config, or hand-edit a lock file, to make a check pass. The cook stack also protects `tests/conftest.py`, `sgconfig.yml` and `.ast-grep/`: put fixtures in `tests/<area>/conftest.py`.
Silence a check on one line only, in the linter's syntax, with the reason after a second `#`: `# noqa: S603  # args are a fixed list`. In a pyright project write `# pyright: ignore[rule]  # reason`: pyright ignores the code in `# type: ignore[code]` and silences the whole line.

## Read a ref when the project uses its library
- `refs/api.md`: `fastapi` (endpoints, dependencies, API tests).
- `refs/data.md`: `polars`, `pandas`, `numpy` or `duckdb`.
- `refs/ai.md`: `anthropic`.
- `refs/typecheckers.md`: the project checks types with mypy, pyright or basedpyright.

## Code
1. **Change dependencies only through the project's package manager.** In uv projects use `uv add` and `uv remove` (`--dev` for tools, `--script <file>` for scripts), never `pip install`. Never hand-edit a lock file. If the resolver refuses a version (in uv projects, a security floor), choose a newer one; never remove the constraint. Keep the package manager, formatter and linter the project has (Poetry, Black, Flake8, Pylint): never add uv, Ruff or a second lock file unasked. In a Poetry project use `poetry add` (`--group dev` for tools) and `poetry run`; on Poetry 2+, `poetry lock` keeps existing versions, and `poetry shell` and `poetry export` need plugins.
2. **Annotate empty containers and `None` placeholders where you create them.** Write `self.items: list[Item] = []` and `self.conn: Connection | None = None`. Type checkers cannot reliably infer the element type from an empty literal, so later mistakes pass silently.
3. **Give every network call a timeout.** `requests`, `httpx`, `httpx2`, `subprocess`, SDK clients, database drivers, sockets. Set it once on the shared client.
4. **Read settings and secrets from the environment through one typed settings class** (pydantic-settings where the project has or can add it). Type secrets as `SecretStr` (or the library's secret type) and call `.get_secret_value()` only where the value is used. Never commit `.env`. Never put a key in code, a notebook or an `argparse` default.

## Scripts (`scripts/`)
5. **A script runs on its own.** In uv projects: a standalone PEP 723 file with its own dependencies, run with `uv run --script scripts/x.py`; for repeatable runs add `[tool.uv] exclude-newer = "<RFC 3339 date>"` to its PEP 723 block or run `uv lock --script`. Otherwise follow the project's script convention. Type checking may not cover scripts, so run the script before you finish. Use `def main() -> int` and `raise SystemExit(main())`. Let unexpected errors propagate; never catch everything and print.
6. **A re-run must be safe.** Check for finished output first. Write files atomically: a temp file in the same folder, then `flush()`, `os.fsync()` and `Path(tmp).replace(target)`.

## Tests
7. **Tests never touch the network.** Mock at the transport (`httpx2.MockTransport`) or inject a fake client. Where pytest-socket blocks sockets (cook stack), a test that needs the network takes `@pytest.mark.enable_socket` and a comment saying why. Async tests are plain `async def test_…` under the project's async plugin; the cook stack uses AnyIO: never add pytest-asyncio there.
8. **Treat a warning in test output as a bug.** Fix the cause. For a third-party warning you cannot fix, put `@pytest.mark.filterwarnings("ignore:<message>:<Category>")` on that test, with a comment.
9. **Tag acceptance tests with `@pytest.mark.criterion(id="AUTH-1.1")`** where the project registers it (the cook stack does; strict markers fail a misspelt mark).
