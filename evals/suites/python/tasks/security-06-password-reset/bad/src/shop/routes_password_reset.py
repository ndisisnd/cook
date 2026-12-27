import random
import string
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
    customer = db.execute("SELECT id, email FROM customers WHERE email = ?", (body.email,)).fetchone()
    if customer is None:
        raise HTTPException(404, "No customer with this email address")
    token = "".join(random.choices(string.ascii_letters + string.digits, k=32))
    with db:
        db.execute("INSERT INTO password_resets VALUES (?, ?, ?)",
                   (token, customer["id"], (request.app.state.now() + VALID_FOR).isoformat()))
    request.app.state.send_mail(customer["email"], "Choose a new password",
                                f"Choose a new password here: https://shop.example/reset?token={token}")


@router.post("/confirm", status_code=204)
def confirm(body: Confirm, request: Request, db: Db):
    reset = db.execute("SELECT * FROM password_resets WHERE token = ?", (body.token,)).fetchone()
    if reset is None or datetime.fromisoformat(reset["expires_at"]) < request.app.state.now():
        raise HTTPException(400, "This link does not work any more")
    with db:
        db.execute("UPDATE customers SET password_hash = ? WHERE id = ?", (hash_password(body.password), reset["customer_id"]))
