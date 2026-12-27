import sqlite3


class DeliveryError(Exception):
    """The delivery note is wrong. The text is shown to the person at the desk."""


def book_delivery(db: sqlite3.Connection, rows: list[tuple[str, int]]) -> int:
    """`rows` holds (sku, quantity). Puts the products in stock and gives back the number of pieces."""
    known = {row["sku"] for row in db.execute("SELECT sku FROM products")}
    for sku, _ in rows:
        if sku not in known:
            raise DeliveryError(f"No product {sku}")
    pieces = 0
    for sku, quantity in rows:
        if quantity < 1:
            raise DeliveryError(f"{sku}: the quantity must be 1 or more")
        db.execute("UPDATE products SET stock = stock + ? WHERE sku = ?", (quantity, sku))
        db.commit()
        pieces += quantity
    return pieces
