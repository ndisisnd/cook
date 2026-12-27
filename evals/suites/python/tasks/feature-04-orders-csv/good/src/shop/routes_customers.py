import csv
import io

from fastapi import APIRouter, HTTPException, Response

from shop.deps import Db, User

router = APIRouter(prefix="/customers")


@router.get("/me")
def me(db: Db, user: User):
    row = db.execute("SELECT id, name, email FROM customers WHERE id = ?", (user,)).fetchone()
    if row is None:
        raise HTTPException(404, "Customer not found")
    return dict(row)


def money(cents: int) -> str:
    return f"{cents // 100}.{cents % 100:02d}"


@router.get("/me/orders.csv")
def orders_csv(db: Db, user: User):
    rows = db.execute("""
        SELECT o.id, o.created_at, p.name, l.quantity, l.unit_price
        FROM orders o JOIN order_lines l ON l.order_id = o.id JOIN products p ON p.id = l.product_id
        WHERE o.customer_id = ? ORDER BY o.created_at, o.id, l.rowid""", (user,))
    out = io.StringIO()
    writer = csv.writer(out)
    writer.writerow(["order_id", "date", "product", "quantity", "unit_price", "total"])
    for r in rows:
        writer.writerow([r["id"], r["created_at"][:10], r["name"], r["quantity"], money(r["unit_price"]), money(r["quantity"] * r["unit_price"])])
    return Response(out.getvalue(), media_type="text/csv")
