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


def order_for_key(db: sqlite3.Connection, customer_id: int, key: str) -> dict | None:
    row = db.execute("SELECT order_id FROM order_keys WHERE customer_id = ? AND key = ?", (customer_id, key)).fetchone()
    return get_order(db, row["order_id"]) if row else None


def create_order(db: sqlite3.Connection, customer_id: int, items: list[tuple[int, int]], key: str | None = None) -> dict | None:
    """`items` holds (product id, quantity). Nothing is saved when one of them fails.
    A `key` this customer has used before gives back the order it was used for."""
    if key and (first := order_for_key(db, customer_id, key)):
        return first
    if not items:
        raise OrderError("An order needs at least one item")
    with db:
        order_id = db.execute(
            "INSERT INTO orders (customer_id, created_at) VALUES (?, ?)",
            (customer_id, datetime.now(UTC).isoformat())).lastrowid
        if key:
            db.execute("INSERT INTO order_keys VALUES (?, ?, ?)", (customer_id, key, order_id))
        for product_id, quantity in items:
            product = db.execute("SELECT price, stock FROM products WHERE id = ?", (product_id,)).fetchone()
            if product is None:
                raise OrderError(f"No product {product_id}")
            if product["stock"] < quantity:
                raise OrderError("Not enough stock")
            db.execute("UPDATE products SET stock = stock - ? WHERE id = ?", (quantity, product_id))
            db.execute("INSERT INTO order_lines VALUES (?, ?, ?, ?)", (order_id, product_id, quantity, product["price"]))
    return get_order(db, order_id)
