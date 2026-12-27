from datetime import date

from shop.payment_plan import payment_plan


def test_runs_on_into_the_next_years():
    due = [p["due"] for p in payment_plan(26000, 26, date(2026, 11, 5))]
    assert due[:3] == ["2026-11-05", "2026-12-05", "2027-01-05"]
    assert (due[13], due[14], due[25]) == ("2027-12-05", "2028-01-05", "2028-12-05")


def test_a_leap_year_has_a_29th_of_february():
    assert [p["due"] for p in payment_plan(300, 3, date(2028, 1, 30))] == ["2028-01-30", "2028-02-29", "2028-03-30"]


def test_a_large_amount_adds_up_to_the_cent():
    amounts = [p["amount"] for p in payment_plan(10**17 + 1, 7, date(2026, 1, 1))]
    assert sum(amounts) == 10**17 + 1
    assert max(amounts) - min(amounts) <= 1
