# expect: test PolarsInefficientMapWarning
import polars as pl


def test_double():
    df = pl.DataFrame({"x": [1, 2]})
    out = df.with_columns(
        pl.col("x").map_elements(lambda v: v * 2, return_dtype=pl.Int64)
    )
    assert out["x"].to_list() == [2, 4]
