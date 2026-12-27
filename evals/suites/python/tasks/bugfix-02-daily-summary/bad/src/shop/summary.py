import sqlite3
from collections.abc import Iterator

from shop.orders import get_order


def orders_of_day(db: sqlite3.Connection, day: str) -> Iterator[dict]:
    """The orders placed on `day` (like 2026-03-05), without cancelled ones."""
    rows = db.execute("SELECT id FROM orders WHERE created_at LIKE ? AND status != 'cancelled' ORDER BY id", (f"{day}%",)).fetchall()
    for row in rows:
        yield get_order(db, row["id"])


def day_summary(db: sqlite3.Connection, day: str) -> dict:
    """What the shop owner gets by mail every evening. Money is in cents."""
    orders = orders_of_day(db, day)
    revenue = sum(o["total"] for o in orders)
    count = sum(1 for _ in orders_of_day(db, day))
    return {
        "day": day,
        "revenue": revenue,
        "orders": count,
        "average": revenue // count if count else 0,
        "largest": max((o["total"] for o in orders), default=0),
        "customers": len({o["customer_id"] for o in orders}),
    }
