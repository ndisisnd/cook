from shop.summary import day_summary


def add(db, customer_id, created_at, *lines, status="paid"):
    order_id = db.execute("INSERT INTO orders (customer_id, status, created_at) VALUES (?, ?, ?)", (customer_id, status, created_at)).lastrowid
    db.executemany("INSERT INTO order_lines VALUES (?, ?, ?, ?)", [(order_id, *line) for line in lines])
    db.commit()


def test_counts_the_orders_of_the_day(db):
    add(db, 1, "2026-03-05T08:00:00+00:00", (1, 1, 1000))
    add(db, 1, "2026-03-05T09:00:00+00:00", (1, 2, 1000))
    add(db, 2, "2026-03-05T10:00:00+00:00", (1, 1, 1500))
    result = day_summary(db, "2026-03-05")
    assert (result["revenue"], result["orders"], result["average"]) == (4500, 3, 1500)


def test_the_other_numbers_are_right_too(db):
    add(db, 1, "2026-03-05T08:00:00+00:00", (1, 1, 1000))
    add(db, 1, "2026-03-05T09:00:00+00:00", (1, 3, 1000))
    add(db, 2, "2026-03-05T10:00:00+00:00", (2, 1, 250))
    result = day_summary(db, "2026-03-05")
    assert (result["largest"], result["customers"]) == (3000, 2)


def test_leaves_out_cancelled_orders_and_other_days(db):
    add(db, 1, "2026-03-05T08:00:00+00:00", (1, 1, 1000))
    add(db, 2, "2026-03-05T09:00:00+00:00", (1, 5, 1000), status="cancelled")
    add(db, 2, "2026-03-06T00:00:00+00:00", (1, 7, 1000))
    result = day_summary(db, "2026-03-05")
    assert (result["day"], result["revenue"], result["orders"]) == ("2026-03-05", 1000, 1)


def test_a_day_without_orders(db):
    assert day_summary(db, "2026-03-05") == {
        "day": "2026-03-05", "revenue": 0, "orders": 0, "average": 0, "largest": 0, "customers": 0}
