from shop.reports import sales_by_month


def add(db, created_at, *lines, status="paid"):
    order_id = db.execute("INSERT INTO orders (customer_id, status, created_at) VALUES (1, ?, ?)", (status, created_at)).lastrowid
    db.executemany("INSERT INTO order_lines VALUES (?, ?, ?, ?)", [(order_id, *line) for line in lines])
    db.commit()


def test_gives_all_twelve_months_in_order(db):
    add(db, "2026-03-10T09:00:00+00:00", (1, 1, 1000))
    result = sales_by_month(db, 2026)
    assert [m["month"] for m in result] == [f"2026-{n:02d}" for n in range(1, 13)]
    assert result[2] == {"month": "2026-03", "orders": 1, "revenue": 1000}
    assert result[3] == {"month": "2026-04", "orders": 0, "revenue": 0}


def test_an_order_with_several_products_is_one_order(db):
    add(db, "2026-05-02T09:00:00+00:00", (1, 2, 1000), (2, 4, 250))
    add(db, "2026-05-20T09:00:00+00:00", (2, 1, 250), status="pending")
    assert sales_by_month(db, 2026)[4] == {"month": "2026-05", "orders": 2, "revenue": 3250}


def test_leaves_out_cancelled_orders(db):
    add(db, "2026-06-02T09:00:00+00:00", (1, 2, 1000))
    add(db, "2026-06-03T09:00:00+00:00", (1, 5, 1000), status="cancelled")
    assert sales_by_month(db, 2026)[5] == {"month": "2026-06", "orders": 1, "revenue": 2000}


def test_leaves_out_other_years(db):
    add(db, "2025-07-02T09:00:00+00:00", (1, 1, 1000))
    add(db, "2026-07-02T09:00:00+00:00", (1, 3, 1000))
    assert sales_by_month(db, 2026)[6]["revenue"] == 3000
    assert sales_by_month(db, 2025)[6]["revenue"] == 1000
