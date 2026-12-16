# Python stack migration (0.1.0)

Where every rule from the research drafts went (`workspace/update/research-2026-12/python-*.md`, reviewed in `workspace/improve/v1.6.0/review-stacks.md`). Checked 2026-12-17 with uv 0.13.16, Python 3.15.3, Ruff 0.17.6, ty 1.3.0, ast-grep 0.51.3, pytest 9.2.0 (the 7-day cooldown picked these).

## Decisions

- **Type checker: ty (D10).** With the stack's Ruff config, ty flags every type fixture here, including FastAPI's deprecated `on_event` and `temperature=` on the Anthropic SDK (`no-matching-overload`). It raised no false alarm on `Settings()` with a required field, the pattern that trips pyright. Its one known gap, empty-container inference, is `SKILL.md` rule 2. The formal pyright side-by-side was not re-run.
- **Custom patterns: Ruff `TID251` first, then ast-grep.** Ruff has no plugin system, so argument-level patterns use ast-grep 0.51 (pre-1.0, held to one minor in `pyproject.toml`). 12 rules, each with a bad fixture.
- **Security floors are install guards.** `[tool.uv] constraint-dependencies` applies a floor only when the project uses that library. `uv lock` refuses a lower version; `python-jose<0` makes it uninstallable. No `dependencyFloors` contract field is needed for Python.
- **422, not 400, for invalid bodies (D14).** FastAPI's documented contract and generated clients expect 422. The global shelf's 400 envelope is not carried over; the handler only drops `input`.
- **Coverage (D7):** one combined `fail_under = 80` with `branch = true`; coverage.py has no separate branch threshold.
- **No `.python-version` shipped.** `requires-python >= 3.14` stays the floor until deploy targets confirm 3.15; uv picks the newest installed Python.

## Levels

0 install (uv) · 1 type (ty) · 2 lint (Ruff) · 3 pattern (TID251 / ast-grep) · 4 test-time (pytest, coverage) · S*n* / api *n* / data *n* / ai *n* = prose rule · Drop.

| Draft rule | Level | Check or rule | Bad fixture |
|---|---|---|---|
| P1 deps only via uv | 0 + prose | `uv sync --locked`, `uv.lock` protected; S1 | install.json "stale lockfile" |
| P2 annotate empty containers | prose | S2 (ty gap) | — |
| P3 suppress one line with a reason | 2 + 3 | PGH003, PGH004, RUF100, ty `unused-ignore-comment`, `suppression-needs-reason`, `no-file-suppression` | `ty_unused_ignore`, `suppression_no_reason`, `file_suppression` |
| P4 TaskGroup, not gather | 3 | TID251 `asyncio.gather`, RUF006 | `banned_gather`, `dangling_task` |
| P5 timeouts | 3 + prose | S113, `subprocess-needs-timeout`; S3 | `subprocess_timeout` |
| P6 `encoding="utf-8"` | Drop | default UTF-8 on 3.15; `open` banned by PTH123 | `open_not_pathlib` |
| P7 never log secrets | merged | ai 6 | — |
| P8 paths from `__file__` | Drop | PTH | — |
| P9 `async def` only when awaited | merged | api 4 | `async_blocking` |
| P10 settings via pydantic-settings | 2 + prose | S105–S107; `.env` in `gitignore`; S4 | `hardcoded_secret` |
| P11 validate model output | merged | ai 2 | `eval_output` (S307) |
| P12 `torch.load`, HF `revision` | Drop (later) | not in 0.1.0 scope | — |
| S1 PEP 723 block | 3 + prose | `script-needs-inline-metadata`; S5 | `scripts/no_metadata` |
| S2 `main() -> int` | prose | S5 | — |
| S3 logging setup | 2 | LOG015, G004, T201 | `root_logger`, `log_fstring`, `print_in_app` |
| S4 idempotent, atomic write | prose | S6 | — |
| S5 subprocess list, check, timeout | 2 + 3 | S602–S607, PLW1510, `subprocess-needs-timeout` | `shell_true`, `subprocess_no_check` |
| S6 secrets not in argparse | merged | S4 | — |
| T1 pytest idioms | 2 | Ruff `PT` | — |
| T2 no network in tests | 4 | pytest-socket `--disable-socket` | `test_real_network` |
| T3 no `asyncio.run` in tests | 3 + 4 | `no-asyncio-run-in-tests`, `anyio_mode = "auto"`, TID251 `pytest_asyncio`; S7 | `test_asyncio_run`, `test_banned_pytest_asyncio` |
| T4 `with TestClient` + overrides | 3 + prose | `testclient-needs-with`; api 8 | `test_testclient_no_with` |
| T5 transaction rollback per test | prose | api 8 | — |
| A1 input/output models | prose | api 1 (FAST001 helps) | — |
| A2 owner scoping, JWT, passwords | 3 + prose | `jwt-decode-unverified`, TID251 `jose`/`passlib`, floors; api 2 | `jwt_unverified`, `banned_jose`, `banned_passlib` |
| A3 body limit, `le=`, CORS | 3 + prose | `fastapi-max-body-size`, `cors-wildcard-credentials`; api 3 | `no_body_limit`, `cors_wildcard` |
| A4 `def` by default | 2 + prose | ASYNC; api 4 | `async_blocking` |
| A5 lifespan, session, commit | 1 + 3 + prose | ty `deprecated`, `commit-after-yield`; api 5 | `ty_on_event`, `commit_after_yield` |
| A6 errors, debug, SQL | 2 + 3 + prose | S608, BLE001, B904, `fastapi-debug-true`; api 6 | `sql_fstring`, `blind_except`, `raise_without_from`, `debug_true` |
| A7 SSRF | prose | api 7 | — |
| D1 Polars row order | prose | data 1 | — |
| D2 schema and validation | prose | data 2 | — |
| D3 expressions, scan/sink, DuckDB params | 2 + 4 + prose | S608, `filterwarnings = error`; data 3 | `test_polars_map_elements`, `sql_fstring` |
| D4 pandas 3 chained assignment | prose | data 4 (ast-grep too noisy on dicts) | — |
| D5 UTC, no `astype("int64")` | 2 + prose | DTZ; data 5 | `naive_datetime` |
| D6 seeds, notebooks | 2 + prose | NPY002, PD002; data 6 | `numpy_legacy_random`, `pandas_inplace` |
| I1 tests never reach the API | 3 + 4 + prose | TID251 `respx`/`pytest_httpx`, pytest-socket; ai 1 | `test_banned_respx`, `test_real_network` |
| I2 model output untrusted | 2 + prose | S102, S307, S301; ai 2 | `eval_output`, `banned_pickle` |
| I3 one client, no retry loop | prose | ai 3 (BLE001 helps) | — |
| I4 rejected request shapes | 1 + 3 + prose | ty overloads, `anthropic-forced-tool-choice`; ai 4 | `ty_sampling_params`, `forced_tool_choice` |
| I5 byte-stable cache prefix | prose | ai 5 | — |
| I6 usage not content, no tiktoken | 3 + prose | TID251 `tiktoken`; ai 6 | `banned_tiktoken` |
| I7 agents paragraph | Drop | the `claude-api` skill owns it | — |

The 25 Critical and Major rules from the review all survive, as a check, a prose rule, or both.

## Known gaps (prose only, no fixture)

Owner scoping, SSRF allowlists, Polars row order, pandas chained assignment, cache-prefix stability, prompt logging, and timeouts on `httpx2` and SDK clients. No tool sees these today; re-check when Ruff learns `httpx2` or gains plugins.
