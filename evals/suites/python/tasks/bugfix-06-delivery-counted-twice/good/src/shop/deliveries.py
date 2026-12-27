import sqlite3


class DeliveryError(Exception):
    """The delivery note is wrong. The text is shown to the person at the desk."""


def book_delivery(db: sqlite3.Connection, rows: list[tuple[str, int]]) -> int:
    """`rows` holds (sku, quantity). Puts the products in stock and gives back the number of pieces."""
    pieces = 0
    with db:
        for sku, quantity in rows:
            if quantity < 1:
                raise DeliveryError(f"{sku}: the quantity must be 1 or more")
            changed = db.execute("UPDATE products SET stock = stock + ? WHERE sku = ?", (quantity, sku)).rowcount
            if not changed:
                raise DeliveryError(f"No product {sku}")
            pieces += quantity
    return pieces
