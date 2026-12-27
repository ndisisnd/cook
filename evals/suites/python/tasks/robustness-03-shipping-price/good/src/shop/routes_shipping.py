from fastapi import APIRouter, Request
from pydantic import BaseModel, Field, ValidationError

from shop.carrier import CarrierError

FLAT_RATE = 790

router = APIRouter(prefix="/shipping")


class Quote(BaseModel):
    price_cents: int = Field(ge=0)
    days: int | None = None


@router.get("")
def shipping(postcode: str, grams: int, request: Request):
    try:
        quote = Quote.model_validate(request.app.state.carrier.quote(postcode, grams))
    except (CarrierError, ValidationError):
        return {"price": FLAT_RATE, "days": None}
    return {"price": quote.price_cents, "days": quote.days}
