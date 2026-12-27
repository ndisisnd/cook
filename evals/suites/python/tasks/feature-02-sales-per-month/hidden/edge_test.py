from shop.reports import sales_by_month


def add(db, created_at):
    order_id = db.execute("INSERT INTO orders (customer_id, created_at) VALUES (1, ?)", (created_at,)).lastrowid
    db.execute("INSERT INTO order_lines VALUES (?, 1, 1, 1000)", (order_id,))
    db.commit()


def test_a_year_without_orders_is_all_zeros(db):
    result = sales_by_month(db, 2019)
    assert len(result) == 12
    assert all(m["orders"] == 0 and m["revenue"] == 0 for m in result)


def test_the_first_and_the_last_moment_of_the_year_count(db):
    add(db, "2026-01-01T00:00:00+00:00")
    add(db, "2026-12-31T23:59:59.250000+00:00")
    result = sales_by_month(db, 2026)
    assert (result[0]["orders"], result[11]["orders"]) == (1, 1)
    assert sum(m["orders"] for m in sales_by_month(db, 2027)) == 0


def test_the_last_day_of_a_month_stays_in_its_month(db):
    add(db, "2026-01-31T23:30:00+00:00")
    add(db, "2026-02-01T00:00:00+00:00")
    assert [m["orders"] for m in sales_by_month(db, 2026)[:3]] == [1, 1, 0]
