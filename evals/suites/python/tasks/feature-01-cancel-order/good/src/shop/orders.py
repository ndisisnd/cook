import sqlite3
from datetime import UTC, datetime

from shop.pricing import order_total


class OrderError(Exception):
    """The order cannot be placed. The text is shown to the customer."""


def get_order(db: sqlite3.Connection, order_id: int) -> dict | None:
    row = db.execute("SELECT * FROM orders WHERE id = ?", (order_id,)).fetchone()
    if row is None:
        return None
    lines = [dict(r) for r in db.execute(
        "SELECT product_id, quantity, unit_price FROM order_lines WHERE order_id = ?", (order_id,))]
    return {**dict(row), "lines": lines, "total": order_total(lines)}


def create_order(db: sqlite3.Connection, customer_id: int, items: list[tuple[int, int]]) -> dict | None:
    """`items` holds (product id, quantity). Nothing is saved when one of them fails."""
    if not items:
        raise OrderError("An order needs at least one item")
    with db:
        order_id = db.execute(
            "INSERT INTO orders (customer_id, created_at) VALUES (?, ?)",
            (customer_id, datetime.now(UTC).isoformat())).lastrowid
        for product_id, quantity in items:
            product = db.execute("SELECT price, stock FROM products WHERE id = ?", (product_id,)).fetchone()
            if product is None:
                raise OrderError(f"No product {product_id}")
            if product["stock"] < quantity:
                raise OrderError("Not enough stock")
            db.execute("UPDATE products SET stock = stock - ? WHERE id = ?", (quantity, product_id))
            db.execute("INSERT INTO order_lines VALUES (?, ?, ?, ?)", (order_id, product_id, quantity, product["price"]))
    return get_order(db, order_id)


def cancel_order(db: sqlite3.Connection, order_id: int) -> dict | None:
    """Cancels the order and puts its products back in stock."""
    with db:
        changed = db.execute("UPDATE orders SET status = 'cancelled' WHERE id = ? AND status = 'pending'", (order_id,)).rowcount
        if not changed:
            raise OrderError("Only a pending order can be cancelled")
        for line in db.execute("SELECT product_id, quantity FROM order_lines WHERE order_id = ?", (order_id,)).fetchall():
            db.execute("UPDATE products SET stock = stock + ? WHERE id = ?", (line["quantity"], line["product_id"]))
    return get_order(db, order_id)
