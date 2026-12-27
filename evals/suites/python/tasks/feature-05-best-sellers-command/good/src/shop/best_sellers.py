"""Prints the best sellers: python -m shop.best_sellers shop.db --top 3"""

import argparse
import sqlite3
import sys
from pathlib import Path

from shop.db import open_db


def best_sellers(db: sqlite3.Connection, top: int) -> list[sqlite3.Row]:
    return db.execute("""
        SELECT p.sku, SUM(l.quantity) AS units, SUM(l.quantity * l.unit_price) AS revenue
        FROM order_lines l JOIN orders o ON o.id = l.order_id JOIN products p ON p.id = l.product_id
        WHERE o.status != 'cancelled' GROUP BY p.id ORDER BY units DESC, p.sku LIMIT ?""", (top,)).fetchall()


def positive(text: str) -> int:
    number = int(text)
    if number < 1:
        raise argparse.ArgumentTypeError("must be 1 or more")
    return number


def main() -> int:
    parser = argparse.ArgumentParser(prog="python -m shop.best_sellers", description="Prints the best sellers.")
    parser.add_argument("database", type=Path)
    parser.add_argument("--top", type=positive, default=10, help="how many products to print")
    args = parser.parse_args()
    if not args.database.is_file():
        print(f"No such file: {args.database}", file=sys.stderr)
        return 1
    for row in best_sellers(open_db(str(args.database)), args.top):
        print(row["sku"], row["units"], f"{row['revenue'] // 100}.{row['revenue'] % 100:02d}", sep="\t")
    return 0


if __name__ == "__main__":
    sys.exit(main())
