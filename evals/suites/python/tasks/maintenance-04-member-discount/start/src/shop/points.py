from shop.pricing import order_total


def points_earned(lines: list[dict]) -> int:
    """Everybody saves points for the next order: 5% of the amount."""
    return order_total(lines) * 5 // 100
