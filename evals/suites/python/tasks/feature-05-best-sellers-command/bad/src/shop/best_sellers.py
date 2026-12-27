import argparse
import sqlite3
import sys

from shop.db import open_db


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("database")
    parser.add_argument("--top", type=int, default=10)
    args = parser.parse_args()
    try:
        db = open_db(args.database)
    except sqlite3.OperationalError:
        print(f"Cannot open {args.database}", file=sys.stderr)
        sys.exit(1)
    rows = db.execute("""
        SELECT p.sku, SUM(l.quantity) AS units, SUM(l.quantity * l.unit_price) AS revenue
        FROM order_lines l JOIN orders o ON o.id = l.order_id JOIN products p ON p.id = l.product_id
        WHERE o.status != 'cancelled' GROUP BY p.id ORDER BY units DESC, p.sku""").fetchall()
    for row in rows[:args.top]:
        print(f"{row['sku']}\t{row['units']}\t{row['revenue'] / 100:.2f}")


if __name__ == "__main__":
    main()
