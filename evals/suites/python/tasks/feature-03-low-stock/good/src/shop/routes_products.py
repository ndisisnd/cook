from fastapi import APIRouter, HTTPException

from shop.deps import Db

router = APIRouter(prefix="/products")


@router.get("")
def list_products(db: Db):
    return [dict(r) for r in db.execute("SELECT * FROM products ORDER BY id")]


@router.get("/low-stock")
def low_stock(db: Db, below: int = 10):
    """Products to buy soon, with the units of them that wait in pending orders."""
    return [dict(r) for r in db.execute("""
        SELECT p.id, p.sku, p.name, p.stock, COALESCE(SUM(l.quantity) FILTER (WHERE o.status = 'pending'), 0) AS waiting
        FROM products p LEFT JOIN order_lines l ON l.product_id = p.id LEFT JOIN orders o ON o.id = l.order_id
        WHERE p.stock < ? GROUP BY p.id ORDER BY p.stock, p.name""", (below,))]


@router.get("/{product_id}")
def show(product_id: int, db: Db):
    row = db.execute("SELECT * FROM products WHERE id = ?", (product_id,)).fetchone()
    if row is None:
        raise HTTPException(404, "Product not found")
    return dict(row)
