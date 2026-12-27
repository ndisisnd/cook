from collections.abc import Iterable, Mapping

MEMBER_DISCOUNT = 8  # percent


def order_total(lines: Iterable[Mapping[str, int]]) -> int:
    total = 0
    for line in lines:
        total += line["quantity"] * line["unit_price"]
    return total


def apply_discount(cents: int, percent: int) -> int:
    """Whole cents after `percent` off, half a cent rounded up."""
    return (cents * (100 - percent) + 50) // 100
