---
name: cook-python
description: Rules the cook python stack's Ruff, ty, ast-grep and pytest config cannot check. Use when writing, reviewing or testing Python in a project that uses the cook python stack.
targets: "Python 3.15 (floor 3.14) · uv 0.13 · Ruff 0.17 · ty 1.x · ast-grep 0.51 · pytest 9"
last_reviewed: 2026-12-17
---
# cook python stack
`typecheck`, `lint` and `test` already enforce the mechanical rules, and each message says the fix. Fix the code. Never loosen the config: `pyproject.toml`, `uv.lock`, `tests/conftest.py`, `sgconfig.yml` and `.ast-grep/` are protected.
If a check must be silenced, do it on one line, with the code and a reason after a second `#`: `# noqa: S603  # args are a fixed list`.

## Read a ref when the project uses its library
- `refs/api.md`: `fastapi` (endpoints, dependencies, API tests).
- `refs/data.md`: `polars`, `pandas`, `numpy` or `duckdb`.
- `refs/ai.md`: `anthropic`.

## Code
1. **Change dependencies only through uv.** Use `uv add` and `uv remove` (`--dev` for tools, `--script <file>` for scripts). Never run `pip install` or edit `uv.lock`. If `uv lock` refuses a version, a security floor blocks it: choose a newer version, never remove the floor.
2. **Annotate empty containers and `None` placeholders where you create them.** Write `self.items: list[Item] = []` and `self.conn: Connection | None = None`. ty cannot infer the element type from an empty literal, so later mistakes pass silently.
3. **Give every network call a timeout.** Ruff checks `requests` and `httpx`, and the stack checks `subprocess`. Nothing checks `httpx2`, SDK clients, database drivers or sockets. Set the timeout once on the shared client.
4. **Read settings and secrets from the environment through one pydantic-settings class.** Type secrets as `SecretStr` and call `.get_secret_value()` only where the value is used. Never commit `.env`. Never put a key in code, a notebook or an `argparse` default.

## Scripts (`scripts/`)
5. **A script is a standalone PEP 723 file.** It runs with `uv run --script scripts/x.py`, with its own dependencies. For repeatable runs, add `[tool.uv] exclude-newer = "<RFC 3339 date>"` to the block, or run `uv lock --script`. ty does not check `scripts/`, so run the script before you finish. Use `def main() -> int` and `raise SystemExit(main())`. Let unexpected errors propagate; never catch everything and print.
6. **A re-run must be safe.** Check for finished output first. Write files atomically: a temp file in the same folder, then `flush()`, `os.fsync()` and `Path(tmp).replace(target)`.

## Tests
7. **Async tests are plain `async def test_…`.** AnyIO runs them. Sockets are blocked: mock at the transport (`httpx2.MockTransport`) or inject a fake client. A test that truly needs the network takes `@pytest.mark.enable_socket` and a comment saying why.
8. **Warnings fail the run.** Fix the cause. For a third-party warning you cannot fix, put `@pytest.mark.filterwarnings("ignore:<message>:<Category>")` on that test, with a comment.
9. **Tag acceptance tests with `@pytest.mark.criterion(id="AUTH-1.1")`.** A misspelt mark name fails the run.
