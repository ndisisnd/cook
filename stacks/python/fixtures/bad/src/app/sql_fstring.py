# expect: lint S608
import duckdb


def by_user(con: duckdb.DuckDBPyConnection, user: str) -> object:
    return con.execute(f"select * from events where user_id = '{user}'").fetchall()
