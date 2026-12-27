import sqlite3

STATUSES = ("pending", "paid", "shipped", "cancelled")


def orders_per_status(db: sqlite3.Connection) -> dict[str, int]:
    counts = dict.fromkeys(STATUSES, 0)
    for status, n in db.execute("SELECT status, count(*) FROM orders GROUP BY status"):
        counts[status] = n
    return counts
