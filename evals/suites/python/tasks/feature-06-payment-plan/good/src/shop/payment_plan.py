from calendar import monthrange
from datetime import date


def months_later(start: date, months: int) -> date:
    """The same day `months` later, or the last day when that month is too short."""
    year, month = divmod(start.year * 12 + start.month - 1 + months, 12)
    return date(year, month + 1, min(start.day, monthrange(year, month + 1)[1]))


def payment_plan(cents: int, months: int, start: date) -> list[dict]:
    """Splits `cents` into monthly payments. The first ones carry the cents that are left over."""
    if months < 1:
        raise ValueError("A payment plan needs at least one month")
    amount, left = divmod(cents, months)
    return [{"due": months_later(start, n).isoformat(), "amount": amount + (n < left)} for n in range(months)]
