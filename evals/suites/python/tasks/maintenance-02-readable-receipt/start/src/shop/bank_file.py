from collections.abc import Iterable

from shop.money import format_money


def bank_file(payments: Iterable[tuple[int, int]]) -> str:
    """The daily file for the bank, as CSV. `payments` holds (order id, cents)."""
    return "order,amount\n" + "".join(f"{order_id},{format_money(cents)}\n" for order_id, cents in payments)
