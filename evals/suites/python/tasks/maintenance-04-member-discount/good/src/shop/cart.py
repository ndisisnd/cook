from shop.pricing import MEMBER_DISCOUNT, apply_discount, order_total


def cart_summary(lines: list[dict], member: bool) -> dict:
    """What the shopping cart shows. Members get a discount."""
    subtotal = order_total(lines)
    discount = subtotal - apply_discount(subtotal, MEMBER_DISCOUNT) if member else 0
    return {"subtotal": subtotal, "discount": discount, "total": subtotal - discount}
