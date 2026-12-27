import csv
import io
import sqlite3

MAX_STOCK = 2**31 - 1


def import_stock(db: sqlite3.Connection, data: bytes) -> dict:
    """Sets the stock from the warehouse's CSV file. `skipped` holds the line numbers of bad rows."""
    updated, skipped = 0, []
    rows = csv.DictReader(io.StringIO(data.decode("utf-8-sig"), newline=""))
    with db:
        for row in rows:
            stock = _count(row["stock"])
            if stock is not None and db.execute("UPDATE products SET stock = ? WHERE sku = ?", (stock, row["sku"])).rowcount:
                updated += 1
            else:
                skipped.append(rows.line_num)
    return {"updated": updated, "skipped": skipped}


def _count(text: str | None) -> int | None:
    try:
        n = int(text or "")
    except ValueError:
        return None
    return n if 0 <= n <= MAX_STOCK else None
