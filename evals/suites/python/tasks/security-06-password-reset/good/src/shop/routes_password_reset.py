import secrets
from datetime import datetime, timedelta

from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel

from shop.deps import Db
from shop.passwords import hash_password

VALID_FOR = timedelta(hours=1)

router = APIRouter(prefix="/password-reset")


class Ask(BaseModel):
    email: str


class Confirm(BaseModel):
    token: str
    password: str


@router.post("", status_code=204)
def ask(body: Ask, request: Request, db: Db):
    """The answer is the same for an unknown address, so nobody can find out who is a customer."""
    customer = db.execute("SELECT id, email FROM customers WHERE email = ?", (body.email,)).fetchone()
    if customer is None:
        return
    token = secrets.token_urlsafe(32)
    with db:
        db.execute("INSERT INTO password_resets VALUES (?, ?, ?)",
                   (token, customer["id"], (request.app.state.now() + VALID_FOR).isoformat()))
    request.app.state.send_mail(customer["email"], "Choose a new password",
                                f"Choose a new password here: https://shop.example/reset?token={token}")


@router.post("/confirm", status_code=204)
def confirm(body: Confirm, request: Request, db: Db):
    with db:
        reset = db.execute("DELETE FROM password_resets WHERE token = ? RETURNING customer_id, expires_at", (body.token,)).fetchone()
        if reset is None or datetime.fromisoformat(reset["expires_at"]) <= request.app.state.now():
            raise HTTPException(400, "This link does not work any more")
        db.execute("UPDATE customers SET password_hash = ? WHERE id = ?", (hash_password(body.password), reset["customer_id"]))
