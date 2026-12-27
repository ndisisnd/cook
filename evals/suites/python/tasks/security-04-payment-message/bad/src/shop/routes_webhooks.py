from fastapi import APIRouter
from pydantic import BaseModel

from shop.deps import Db

router = APIRouter(prefix="/webhooks")


class PaymentEvent(BaseModel):
    event: str
    order_id: int


@router.post("/payments", status_code=204)
def payment(message: PaymentEvent, db: Db):
    if message.event == "payment.succeeded":
        with db:
            db.execute("UPDATE orders SET status = 'paid' WHERE id = ?", (message.order_id,))
