import sqlite3
from typing import Annotated

from fastapi import Depends, Header, HTTPException, Request


def get_db(request: Request) -> sqlite3.Connection:
    return request.app.state.db


def current_user(x_user_id: Annotated[int | None, Header()] = None) -> int:
    if x_user_id is None or x_user_id <= 0:
        raise HTTPException(401, "Sign in first")
    return x_user_id


Db = Annotated[sqlite3.Connection, Depends(get_db)]
User = Annotated[int, Depends(current_user)]
