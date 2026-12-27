from datetime import date

import pytest

from shop.payment_plan import payment_plan


def test_splits_an_amount_that_divides_evenly():
    assert payment_plan(9000, 3, date(2026, 3, 15)) == [
        {"due": "2026-03-15", "amount": 3000}, {"due": "2026-04-15", "amount": 3000}, {"due": "2026-05-15", "amount": 3000}]


def test_the_first_payments_carry_the_extra_cents():
    assert [p["amount"] for p in payment_plan(10001, 3, date(2026, 3, 15))] == [3334, 3334, 3333]
    assert [p["amount"] for p in payment_plan(10000, 6, date(2026, 3, 15))] == [1667, 1667, 1667, 1667, 1666, 1666]


def test_a_short_month_does_not_move_the_later_payments():
    assert [p["due"] for p in payment_plan(5000, 5, date(2026, 1, 31))] == [
        "2026-01-31", "2026-02-28", "2026-03-31", "2026-04-30", "2026-05-31"]


def test_fewer_than_one_month_is_refused():
    for months in (0, -2):
        with pytest.raises(ValueError):
            payment_plan(5000, months, date(2026, 1, 31))
