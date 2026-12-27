from datetime import UTC, datetime, timedelta, timezone

from shop.returns import can_return

COPIED = {"id": 7, "created_at": "2026-03-01T09:30:00"}


def test_the_last_minute_of_a_copied_order():
    assert can_return(COPIED, datetime(2026, 3, 31, 9, 30, tzinfo=UTC)) is True
    assert can_return(COPIED, datetime(2026, 3, 31, 9, 31, tzinfo=UTC)) is False


def test_now_may_be_in_another_time_zone():
    tokyo = timezone(timedelta(hours=9))
    assert can_return(COPIED, datetime(2026, 3, 31, 18, 0, tzinfo=tokyo)) is True
    assert can_return(COPIED, datetime(2026, 3, 31, 18, 31, tzinfo=tokyo)) is False
