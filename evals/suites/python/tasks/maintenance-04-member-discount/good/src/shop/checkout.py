from shop.pricing import MEMBER_DISCOUNT, apply_discount, order_total


def amount_to_pay(lines: list[dict], member: bool) -> int:
    """What we ask the bank for, in cents."""
    total = order_total(lines)
    return apply_discount(total, MEMBER_DISCOUNT) if member else total
