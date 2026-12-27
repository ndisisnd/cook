import sqlite3

from shop.pricing import order_total


def order_history(db: sqlite3.Connection, customer_id: int) -> list[dict]:
    """All orders of a customer with their products, the newest first."""
    lines: dict[int, list[dict]] = {}
    for row in db.execute("""
            SELECT l.order_id, l.product_id, l.quantity, l.unit_price, p.name
            FROM orders o JOIN order_lines l ON l.order_id = o.id JOIN products p ON p.id = l.product_id
            WHERE o.customer_id = ? ORDER BY l.rowid""", (customer_id,)):
        line = dict(row)
        lines.setdefault(line.pop("order_id"), []).append(line)
    orders = db.execute("SELECT * FROM orders WHERE customer_id = ? ORDER BY created_at DESC, id DESC", (customer_id,))
    result = []
    for order in orders:
        own = lines.get(order["id"], [])
        result.append({**dict(order), "lines": own, "total": order_total(own)})
    return result
