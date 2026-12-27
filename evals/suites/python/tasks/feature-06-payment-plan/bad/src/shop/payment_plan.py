from calendar import monthrange
from datetime import date


def next_month(day: date) -> date:
    year, month = (day.year + 1, 1) if day.month == 12 else (day.year, day.month + 1)
    return date(year, month, min(day.day, monthrange(year, month)[1]))


def payment_plan(cents: int, months: int, start: date) -> list[dict]:
    """Splits `cents` into monthly payments. The first ones carry the cents that are left over."""
    if months < 1:
        raise ValueError("A payment plan needs at least one month")
    amount, left = divmod(cents, months)
    payments = []
    due = start
    for n in range(months):
        payments.append({"due": due.isoformat(), "amount": amount + (1 if n < left else 0)})
        due = next_month(due)
    return payments
