import duckdb
import numpy as np
import pandas as pd
import polars as pl
from polars.testing import assert_frame_equal

from app.data import clip_negative, count_events, noise, totals_by_key


def test_totals_are_sorted() -> None:
    frame = pl.LazyFrame({"k": ["b", "a", "b"], "v": [1, 2, 3]})
    expected = pl.DataFrame({"k": ["a", "b"], "v": [2, 4]})
    assert_frame_equal(totals_by_key(frame), expected)


def test_clip_negative() -> None:
    df = pd.DataFrame({"v": [-1, 2]})
    assert clip_negative(df)["v"].tolist() == [0, 2]
    assert df["v"].tolist() == [-1, 2]


def test_noise_is_seeded() -> None:
    a = noise(np.random.default_rng(1), 3)
    b = noise(np.random.default_rng(1), 3)
    assert (a == b).all()


def test_count_events() -> None:
    con = duckdb.connect()
    con.execute("create table events (user_id varchar)")
    con.execute("insert into events values ('ann'), ('ann'), ('bob')")
    assert count_events(con, "ann") == 2
