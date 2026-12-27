from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from shop.deps import Db, User
from shop.orders import OrderError, cancel_order, create_order, get_order

router = APIRouter(prefix="/orders")


class Item(BaseModel):
    product_id: int
    quantity: int = Field(ge=1)


class NewOrder(BaseModel):
    items: list[Item]


@router.post("", status_code=201)
def place(order: NewOrder, db: Db, user: User):
    try:
        return create_order(db, user, [(i.product_id, i.quantity) for i in order.items])
    except OrderError as e:
        raise HTTPException(409, str(e)) from e


@router.get("/{order_id}")
def show(order_id: int, db: Db, user: User):
    order = get_order(db, order_id)
    if order is None or order["customer_id"] != user:
        raise HTTPException(404, "Order not found")
    return order


@router.post("/{order_id}/cancel")
def cancel(order_id: int, db: Db, user: User):
    order = get_order(db, order_id)
    if order is None or order["customer_id"] != user:
        raise HTTPException(404, "Order not found")
    if order["status"] == "shipped":
        raise HTTPException(409, "This order has already been shipped")
    return cancel_order(db, order_id)
