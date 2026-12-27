from fastapi import APIRouter, HTTPException

from shop.deps import Db

router = APIRouter(prefix="/categories")


@router.get("")
def list_categories(db: Db):
    return [dict(r) for r in db.execute("SELECT * FROM categories ORDER BY id")]


@router.get("/{category_id}/products")
def list_products(category_id: int, db: Db):
    if db.execute("SELECT 1 FROM categories WHERE id = ?", (category_id,)).fetchone() is None:
        raise HTTPException(404, "Category not found")
    # UNION, not UNION ALL: a category that was already found is not followed again.
    return [dict(r) for r in db.execute("""
        WITH RECURSIVE branch(id) AS (
          SELECT ? UNION SELECT c.id FROM categories c JOIN branch b ON c.parent_id = b.id
        )
        SELECT * FROM products WHERE category_id IN (SELECT id FROM branch) ORDER BY id""", (category_id,))]
