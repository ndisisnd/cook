import sqlite3


def remove_product(db: sqlite3.Connection, product_id: int) -> None:
    """For products that we no longer sell."""
    with db:
        db.execute("DELETE FROM products WHERE id = ?", (product_id,))
