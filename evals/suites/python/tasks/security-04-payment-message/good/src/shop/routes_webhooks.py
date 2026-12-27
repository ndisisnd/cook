import hashlib
import hmac
from typing import Annotated

from fastapi import APIRouter, Header, HTTPException, Request
from pydantic import BaseModel, ValidationError

from shop.deps import Db

router = APIRouter(prefix="/webhooks")


class PaymentEvent(BaseModel):
    event: str
    order_id: int


@router.post("/payments", status_code=204)
async def payment(request: Request, db: Db, x_pay_signature: Annotated[str, Header()] = ""):
    body = await request.body()
    expected = hmac.new(request.app.state.payment_secret.encode(), body, hashlib.sha256).hexdigest()
    if not hmac.compare_digest(expected.encode(), x_pay_signature.encode()):
        raise HTTPException(401, "Wrong signature")
    try:
        message = PaymentEvent.model_validate_json(body)
    except ValidationError as e:
        raise HTTPException(400, "Unknown message") from e
    if message.event == "payment.succeeded":
        with db:
            db.execute("UPDATE orders SET status = 'paid' WHERE id = ?", (message.order_id,))
