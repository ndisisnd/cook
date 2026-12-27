import sqlite3

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from shop.deps import Db, User

router = APIRouter(prefix="/customers")


class Changes(BaseModel):
    name: str | None = None
    email: str | None = None


@router.get("/me")
def me(db: Db, user: User):
    row = db.execute("SELECT id, name, email FROM customers WHERE id = ?", (user,)).fetchone()
    if row is None:
        raise HTTPException(404, "Customer not found")
    return dict(row)


@router.patch("/me")
def change_me(changes: Changes, db: Db, user: User):
    try:
        with db:
            db.execute("UPDATE customers SET name = coalesce(?, name), email = coalesce(?, email) WHERE id = ?",
                       (changes.name, changes.email, user))
    except sqlite3.IntegrityError as e:
        raise HTTPException(409, "This email address is already in use") from e
    return me(db, user)
