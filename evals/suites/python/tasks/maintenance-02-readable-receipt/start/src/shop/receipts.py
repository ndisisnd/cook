from shop.money import format_money
from shop.pricing import order_total


def receipt_text(lines: list[dict], discount: int = 0) -> str:
    """The receipt that the customer gets by mail. `discount` is in cents."""
    total = order_total(lines)
    out = [f"{line['quantity']} x {format_money(line['unit_price'])} = {format_money(line['quantity'] * line['unit_price'])}" for line in lines]
    if discount:
        out.append(f"Discount: {format_money(-discount)}")
    out.append(f"Total: {format_money(total - discount)}")
    return "\n".join(out)
