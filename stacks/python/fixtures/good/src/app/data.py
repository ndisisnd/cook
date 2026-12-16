"""Data helpers: Polars, pandas, NumPy and DuckDB."""

import duckdb
import numpy as np
import numpy.typing as npt
import pandas as pd
import polars as pl


def totals_by_key(frame: pl.LazyFrame) -> pl.DataFrame:
    # Polars 2 lazy queries do not keep row order: sort before anyone relies on it.
    return frame.group_by("k").agg(pl.col("v").sum()).sort("k").collect()


def clip_negative(df: pd.DataFrame) -> pd.DataFrame:
    out = df.copy(deep=False)
    out.loc[out["v"] < 0, "v"] = 0
    return out


def noise(rng: np.random.Generator, n: int) -> npt.NDArray[np.float64]:
    return rng.random(n)


def count_events(con: duckdb.DuckDBPyConnection, user: str) -> int:
    row = con.execute(
        "select count(*) from events where user_id = ?", [user]
    ).fetchone()
    return 0 if row is None else int(row[0])
