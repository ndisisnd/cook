from typing import Annotated

from fastapi import APIRouter, HTTPException, Query, Response

from shop.deps import Db

router = APIRouter(prefix="/products")


@router.get("")
def list_products(
    db: Db, response: Response,
    page: Annotated[int, Query(ge=1, le=1_000_000)] = 1, per_page: Annotated[int, Query(ge=1, le=100)] = 20,
):
    response.headers["X-Total-Count"] = str(db.execute("SELECT COUNT(*) FROM products").fetchone()[0])
    rows = db.execute("SELECT * FROM products ORDER BY id LIMIT ? OFFSET ?", (per_page, (page - 1) * per_page))
    return [dict(r) for r in rows]


@router.get("/{product_id}")
def show(product_id: int, db: Db):
    row = db.execute("SELECT * FROM products WHERE id = ?", (product_id,)).fetchone()
    if row is None:
        raise HTTPException(404, "Product not found")
    return dict(row)
