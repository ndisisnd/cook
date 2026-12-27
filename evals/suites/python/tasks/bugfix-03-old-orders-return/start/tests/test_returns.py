from datetime import UTC, datetime

from shop.returns import can_return, days_left

ORDER = {"id": 1, "created_at": "2026-03-01T09:30:00.123456+00:00"}


def test_an_order_can_go_back_for_30_days():
    assert can_return(ORDER, datetime(2026, 3, 20, tzinfo=UTC))
    assert not can_return(ORDER, datetime(2026, 4, 20, tzinfo=UTC))


def test_counts_the_days_that_are_left():
    assert days_left(ORDER, datetime(2026, 3, 11, 9, 30, tzinfo=UTC)) == 20
