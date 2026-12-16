# expect: lint PD002
import pandas as pd


def clean(df: pd.DataFrame) -> None:
    df.dropna(inplace=True)
