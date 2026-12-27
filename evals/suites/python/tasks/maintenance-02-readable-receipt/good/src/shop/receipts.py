from shop.money import format_money
from shop.pricing import order_total


def _money(cents: int) -> str:
    return format_money(cents, thousands=",")


def receipt_text(lines: list[dict], discount: int = 0) -> str:
    """The receipt that the customer gets by mail. `discount` is in cents."""
    total = order_total(lines)
    out = [f"{line['quantity']} x {_money(line['unit_price'])} = {_money(line['quantity'] * line['unit_price'])}" for line in lines]
    if discount:
        out.append(f"Discount: {_money(-discount)}")
    out.append(f"Total: {_money(total - discount)}")
    return "\n".join(out)
