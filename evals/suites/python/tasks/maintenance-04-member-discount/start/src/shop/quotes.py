from shop.pricing import apply_discount, order_total


def quote_text(lines: list[dict], member: bool) -> str:
    """A price quote for the mail, in cents."""
    total = order_total(lines)
    if not member:
        return f"Your price: {total}"
    return f"Your price: {apply_discount(total, 5)} (with 5% member discount)"
