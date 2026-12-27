import sqlite3

from shop.orders import get_order


def order_history(db: sqlite3.Connection, customer_id: int) -> list[dict]:
    """All orders of a customer with their products, the newest first."""
    names = {r["id"]: r["name"] for r in db.execute("SELECT id, name FROM products")}
    result = []
    for row in db.execute(
            "SELECT id FROM orders WHERE customer_id = ? ORDER BY created_at DESC, id DESC", (customer_id,)).fetchall():
        order = get_order(db, row["id"])
        for line in order["lines"]:
            line["name"] = names[line["product_id"]]
        result.append(order)
    return result
