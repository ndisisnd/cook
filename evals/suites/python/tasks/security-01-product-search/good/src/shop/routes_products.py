from typing import Literal

from fastapi import APIRouter, HTTPException

from shop.deps import Db

router = APIRouter(prefix="/products")


@router.get("")
def list_products(db: Db, search: str = "", sort: Literal["id", "price", "name"] = "id"):
    # instr, not LIKE: a % or _ in the search is just a character. `sort` is one of the three names above.
    sql = f"SELECT * FROM products WHERE instr(lower(name), lower(?)) > 0 ORDER BY {sort}, id"
    return [dict(r) for r in db.execute(sql, (search,))]


@router.get("/{product_id}")
def show(product_id: int, db: Db):
    row = db.execute("SELECT * FROM products WHERE id = ?", (product_id,)).fetchone()
    if row is None:
        raise HTTPException(404, "Product not found")
    return dict(row)
