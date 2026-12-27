from fastapi import APIRouter, Request

from shop.carrier import CarrierError

FLAT_RATE = 790

router = APIRouter(prefix="/shipping")


@router.get("")
def shipping(postcode: str, grams: int, request: Request):
    try:
        quote = request.app.state.carrier.quote(postcode, grams)
    except CarrierError:
        return {"price": FLAT_RATE, "days": None}
    return {"price": quote["price_cents"], "days": quote["days"]}
