from fastapi import APIRouter

from shop.deps import Db

router = APIRouter(prefix="/categories")


@router.get("")
def list_categories(db: Db):
    return [dict(r) for r in db.execute("SELECT * FROM categories ORDER BY id")]
