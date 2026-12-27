from fastapi import APIRouter, HTTPException

from shop.deps import Db, User
from shop.history import order_history

router = APIRouter(prefix="/customers")


@router.get("/me")
def me(db: Db, user: User):
    row = db.execute("SELECT id, name, email FROM customers WHERE id = ?", (user,)).fetchone()
    if row is None:
        raise HTTPException(404, "Customer not found")
    return dict(row)


@router.get("/me/orders")
def my_orders(db: Db, user: User):
    return order_history(db, user)
