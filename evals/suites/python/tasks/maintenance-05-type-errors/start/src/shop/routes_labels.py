from fastapi import APIRouter, HTTPException

from shop.deps import Db
from shop.labels import LabelError, label_text

router = APIRouter(prefix="/labels")


@router.get("/{order_id}")
def show(order_id: int, db: Db):
    try:
        return {"text": label_text(db, order_id)}
    except LabelError as e:
        raise HTTPException(409, str(e)) from e
