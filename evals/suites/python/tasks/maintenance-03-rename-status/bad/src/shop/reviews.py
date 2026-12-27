import sqlite3


def add_review(db: sqlite3.Connection, product_id: int, text: str) -> int | None:
    with db:
        return db.execute("INSERT INTO reviews (product_id, text) VALUES (?, ?)", (product_id, text)).lastrowid


def reviews_to_check(db: sqlite3.Connection) -> list[dict]:
    """Reviews that nobody has read yet."""
    return [dict(r) for r in db.execute("SELECT * FROM reviews WHERE status = 'awaiting_payment' ORDER BY id")]


def approve(db: sqlite3.Connection, review_id: int) -> None:
    with db:
        db.execute("UPDATE reviews SET status = 'approved' WHERE id = ?", (review_id,))
