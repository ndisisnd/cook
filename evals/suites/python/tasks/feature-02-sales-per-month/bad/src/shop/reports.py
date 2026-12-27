import sqlite3


def sales_by_month(db: sqlite3.Connection, year: int) -> list[dict]:
    rows = db.execute("""
        SELECT strftime('%m', o.created_at) AS month, COUNT(*) AS orders, SUM(l.quantity * l.unit_price) AS revenue
        FROM orders o JOIN order_lines l ON l.order_id = o.id
        WHERE o.status != 'cancelled' AND o.created_at BETWEEN ? AND ?
        GROUP BY month""", (f"{year}-01-01", f"{year}-12-31"))
    found = {int(row["month"]): row for row in rows}
    result = []
    for month in range(1, 13):
        row = found.get(month)
        result.append({
            "month": f"{year}-{month:02d}",
            "orders": row["orders"] if row else 0,
            "revenue": row["revenue"] if row else 0,
        })
    return result
