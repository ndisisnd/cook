"""Address labels for the packers."""

import sqlite3

from shop.orders import get_order


class LabelError(Exception):
    """There can be no label for this order. The text is shown to the packer."""


def find_address(db: sqlite3.Connection, customer_id: int) -> dict | None:
    row = db.execute("SELECT street, postcode, city FROM addresses WHERE customer_id = ?", (customer_id,)).fetchone()
    return dict(row) if row else None


def has_address(db: sqlite3.Connection, customer_id: int) -> bool:
    return find_address(db, customer_id) is not None


def label_text(db: sqlite3.Connection, order_id: int) -> str:
    """Raises LabelError when there can be no label."""
    order = get_order(db, order_id)
    if order is None:
        raise LabelError("This order does not exist")
    if order["status"] == "cancelled":
        raise LabelError("This order was cancelled")
    address = find_address(db, order["customer_id"])
    if address is None:
        raise LabelError("This customer has no address")
    return f"{address['street']}\n{address['postcode']} {address['city']}\nOrder {order_id}"
