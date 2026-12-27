import sqlite3


def import_stock(db: sqlite3.Connection, data: bytes) -> dict:
    """Sets the stock from the warehouse's CSV file."""
    updated = 0
    skipped = []
    lines = [line for line in data.decode().splitlines() if line]
    for number, line in enumerate(lines[1:], start=2):
        try:
            sku, _name, stock = line.split(",")
            cur = db.execute("UPDATE products SET stock = ? WHERE sku = ?", (int(stock), sku))
        except ValueError:
            skipped.append(number)
            continue
        if cur.rowcount == 0:
            skipped.append(number)
        else:
            updated += 1
    db.commit()
    return {"updated": updated, "skipped": skipped}
