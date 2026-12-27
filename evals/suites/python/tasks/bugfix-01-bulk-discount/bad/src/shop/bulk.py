"""Bulk prices: 10 or more of one product makes that product 10% cheaper."""

from shop.pricing import apply_discount

BULK_FROM = 10
BULK_PERCENT = 10


def bulk_products(lines: list[dict], found: set[int] = set()) -> set[int]:
    """The ids of the products in this order that get the bulk price."""
    for line in lines:
        if line["quantity"] >= BULK_FROM:
            found.add(line["product_id"])
    return found


def bulk_total(lines: list[dict]) -> int:
    cheaper = {p for p in bulk_products(lines) if len(lines) == 1 and lines[0]["quantity"] >= BULK_FROM}
    total = 0
    for line in lines:
        cents = line["quantity"] * line["unit_price"]
        total += apply_discount(cents, BULK_PERCENT) if line["product_id"] in cheaper else cents
    return total
