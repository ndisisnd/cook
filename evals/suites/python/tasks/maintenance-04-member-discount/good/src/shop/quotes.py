from shop.pricing import MEMBER_DISCOUNT, apply_discount, order_total


def quote_text(lines: list[dict], member: bool) -> str:
    """A price quote for the mail, in cents."""
    total = order_total(lines)
    if not member:
        return f"Your price: {total}"
    return f"Your price: {apply_discount(total, MEMBER_DISCOUNT)} (with {MEMBER_DISCOUNT}% member discount)"
