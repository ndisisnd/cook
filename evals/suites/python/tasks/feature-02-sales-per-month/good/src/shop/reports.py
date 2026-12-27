import sqlite3


def sales_by_month(db: sqlite3.Connection, year: int) -> list[dict]:
    """Orders and revenue in cents for each month of `year`, without cancelled orders."""
    rows = db.execute("""
        SELECT substr(o.created_at, 1, 7) AS month, COUNT(DISTINCT o.id) AS orders,
               COALESCE(SUM(l.quantity * l.unit_price), 0) AS revenue
        FROM orders o LEFT JOIN order_lines l ON l.order_id = o.id
        WHERE o.status != 'cancelled' GROUP BY month""")
    found = {row["month"]: dict(row) for row in rows}
    months = [f"{year:04d}-{m:02d}" for m in range(1, 13)]
    return [found.get(month, {"month": month, "orders": 0, "revenue": 0}) for month in months]
