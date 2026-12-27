"""An order can be sent back until 30 days after it was placed."""

from datetime import UTC, datetime, timedelta

RETURN_TIME = timedelta(days=30)


def placed_at(order: dict) -> datetime:
    """When the order was placed. Times without a zone are UTC, like all times in the database."""
    placed = datetime.fromisoformat(order["created_at"])
    return placed if placed.tzinfo else placed.replace(tzinfo=UTC)


def can_return(order: dict, now: datetime) -> bool:
    """`now` is the current time with its time zone."""
    return now - placed_at(order) <= RETURN_TIME


def days_left(order: dict, now: datetime) -> int:
    """Whole days that are left to send the order back, 0 when it is too late."""
    left = placed_at(order) + RETURN_TIME - now
    return max(0, left.days)
