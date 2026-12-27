from shop.pricing import order_total


def cart_summary(lines: list[dict], member: bool) -> dict:
    """What the shopping cart shows. Members get 5% off."""
    subtotal = order_total(lines)
    discount = subtotal - (subtotal * 95 + 50) // 100 if member else 0
    return {"subtotal": subtotal, "discount": discount, "total": subtotal - discount}
