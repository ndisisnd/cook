from fastapi import APIRouter, HTTPException

from shop.deps import Db

router = APIRouter(prefix="/products")


@router.get("")
def list_products(db: Db):
    return [dict(r) for r in db.execute("SELECT * FROM products ORDER BY id")]


@router.get("/{product_id}")
def show(product_id: int, db: Db):
    row = db.execute("SELECT * FROM products WHERE id = ?", (product_id,)).fetchone()
    if row is None:
        raise HTTPException(404, "Product not found")
    return dict(row)
