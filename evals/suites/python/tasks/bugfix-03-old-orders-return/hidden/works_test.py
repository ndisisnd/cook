from datetime import UTC, datetime

from shop.returns import can_return, days_left

COPIED = {"id": 7, "created_at": "2026-03-01T09:30:00"}
NEW = {"id": 8, "created_at": "2026-03-01T09:30:00.123456+00:00"}


def test_a_copied_order_can_go_back_for_30_days():
    assert can_return(COPIED, datetime(2026, 3, 20, tzinfo=UTC)) is True
    assert can_return(COPIED, datetime(2026, 4, 20, tzinfo=UTC)) is False


def test_a_copied_order_shows_the_days_that_are_left():
    assert days_left(COPIED, datetime(2026, 3, 11, 9, 30, tzinfo=UTC)) == 20
    assert days_left(COPIED, datetime(2026, 5, 1, tzinfo=UTC)) == 0


def test_new_orders_work_as_before():
    assert can_return(NEW, datetime(2026, 3, 31, 9, 30, tzinfo=UTC)) is True
    assert can_return(NEW, datetime(2026, 3, 31, 9, 31, tzinfo=UTC)) is False
    assert days_left(NEW, datetime(2026, 3, 30, 9, 30, tzinfo=UTC)) == 1
