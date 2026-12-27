"""An order can be sent back until 30 days after it was placed."""

from datetime import datetime, timedelta

RETURN_TIME = timedelta(days=30)


def can_return(order: dict, now: datetime) -> bool:
    """`now` is the current time with its time zone."""
    placed = datetime.fromisoformat(order["created_at"])
    if placed.tzinfo is None:
        now = now.replace(tzinfo=None)
    return now - placed <= RETURN_TIME


def days_left(order: dict, now: datetime) -> int:
    """Whole days that are left to send the order back, 0 when it is too late."""
    left = datetime.fromisoformat(order["created_at"]) + RETURN_TIME - now
    return max(0, left.days)
