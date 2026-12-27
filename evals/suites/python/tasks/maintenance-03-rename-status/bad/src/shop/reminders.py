import sqlite3


def orders_to_remind(db: sqlite3.Connection, before: str) -> list[int]:
    """Orders placed before that time that still have to be paid."""
    rows = db.execute("SELECT id FROM orders WHERE status = 'awaiting_payment' AND created_at < ? ORDER BY id", (before,))
    return [r["id"] for r in rows]
