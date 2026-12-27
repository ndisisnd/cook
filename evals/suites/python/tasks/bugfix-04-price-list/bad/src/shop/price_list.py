"""Takes over the prices from the supplier's price list."""

import math
import sqlite3


def to_cents(text: str) -> int:
    """'12.50' becomes 1250. Raises ValueError when the text is not a price."""
    return math.ceil(float(text) * 100)


def apply_price_list(db: sqlite3.Connection, rows: list[dict]) -> list[str]:
    """Each row has a sku and a price like '12.50'. Gives back the skus whose price cannot be read."""
    unreadable = []
    with db:
        for row in rows:
            try:
                cents = to_cents(row["price"])
            except ValueError:
                unreadable.append(row["sku"])
                continue
            db.execute("UPDATE products SET price = ? WHERE sku = ?", (cents, row["sku"]))
    return unreadable
