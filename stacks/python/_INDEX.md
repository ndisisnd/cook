<!-- Hand-maintained routing index. Read in place by scripts/cook_route.py (STACK_SHELVES); stack setup does not copy it. -->
# python Skills Index

## File Match (auto-check against the file you are editing)

| Skill | File pattern | Keywords |
| ----- | ------------ | -------- |
| **python** | `**/*.py`, `**/*.pyi` | uv, pytest, ruff, pydantic, pydantic-settings, PEP 723, pyproject.toml, uv.lock |
| python → api ref | `content:fastapi` | fastapi, TestClient, APIRouter, dependency_overrides |
| python → data ref | `content:polars`, `content:pandas`, `content:numpy`, `content:duckdb` | polars, pandas, numpy, duckdb, dataframe, marimo |
| python → ai ref | `content:anthropic` | anthropic, AsyncAnthropic |
| python → typecheckers ref | `mypy.ini`, `.mypy.ini`, `pyrightconfig.json` | mypy, pyright, basedpyright |

> Load `<SKILLS>/../stacks/python/SKILL.md` for any `.py` or `.pyi` file; it holds the dependency, typing, timeout, settings, script and test rules.
> Load `<SKILLS>/../stacks/python/refs/api.md` for FastAPI, `<SKILLS>/../stacks/python/refs/data.md` for Polars, pandas, NumPy or DuckDB, `<SKILLS>/../stacks/python/refs/ai.md` for the Anthropic SDK, and `<SKILLS>/../stacks/python/refs/typecheckers.md` for mypy or pyright work.
