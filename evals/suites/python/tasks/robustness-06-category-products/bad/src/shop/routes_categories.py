from fastapi import APIRouter, HTTPException

from shop.deps import Db

router = APIRouter(prefix="/categories")


@router.get("")
def list_categories(db: Db):
    return [dict(r) for r in db.execute("SELECT * FROM categories ORDER BY id")]


def products_below(db, category_id: int) -> list[dict]:
    found = [dict(r) for r in db.execute("SELECT * FROM products WHERE category_id = ?", (category_id,))]
    for child in db.execute("SELECT id FROM categories WHERE parent_id = ?", (category_id,)).fetchall():
        found += products_below(db, child["id"])
    return found


@router.get("/{category_id}/products")
def list_products(category_id: int, db: Db):
    if db.execute("SELECT 1 FROM categories WHERE id = ?", (category_id,)).fetchone() is None:
        raise HTTPException(404, "Category not found")
    return sorted(products_below(db, category_id), key=lambda p: p["id"])
