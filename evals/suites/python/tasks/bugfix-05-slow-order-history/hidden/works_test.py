def add(db, customer_id, created_at, *lines, status="paid"):
    order_id = db.execute("INSERT INTO orders (customer_id, status, created_at) VALUES (?, ?, ?)", (customer_id, status, created_at)).lastrowid
    db.executemany("INSERT INTO order_lines VALUES (?, ?, ?, ?)", [(order_id, *line) for line in lines])
    db.commit()


def sorted_lines(order):
    return {**order, "lines": sorted(order["lines"], key=lambda line: line["product_id"])}


def test_the_answer_stays_the_same(client, db, ada):
    add(db, 1, "2026-03-05T08:00:00+00:00", (1, 1, 900), (2, 3, 250))
    add(db, 2, "2026-03-05T09:00:00+00:00", (1, 1, 1000))
    add(db, 1, "2026-03-07T08:00:00+00:00", (3, 2, 4500), status="pending")
    assert [sorted_lines(o) for o in client.get("/customers/me/orders", headers=ada).json()] == [
        {"id": 3, "customer_id": 1, "status": "pending", "created_at": "2026-03-07T08:00:00+00:00", "total": 9000,
         "lines": [{"product_id": 3, "quantity": 2, "unit_price": 4500, "name": "Bag"}]},
        {"id": 1, "customer_id": 1, "status": "paid", "created_at": "2026-03-05T08:00:00+00:00", "total": 1650,
         "lines": [{"product_id": 1, "quantity": 1, "unit_price": 900, "name": "Mug"},
                   {"product_id": 2, "quantity": 3, "unit_price": 250, "name": "Pen"}]}]


def test_more_orders_do_not_need_more_queries(client, db, ada):
    for n in range(60):
        add(db, 1, f"2026-03-05T08:{n:02d}:00+00:00", (1, 1, 1000), (2, 1, 250))
    queries = []
    db.set_trace_callback(queries.append)
    orders = client.get("/customers/me/orders", headers=ada).json()
    db.set_trace_callback(None)
    assert len(orders) == 60
    assert len(queries) <= 10, f"{len(queries)} queries for 60 orders"


def test_more_products_do_not_need_more_queries(client, db, ada):
    db.executemany("INSERT INTO products (id, sku, name, price) VALUES (?, ?, 'x', 100)", [(n, f"S{n}") for n in range(10, 50)])
    add(db, 1, "2026-03-05T08:00:00+00:00", *((n, 1, 100) for n in range(10, 50)))
    queries = []
    db.set_trace_callback(queries.append)
    orders = client.get("/customers/me/orders", headers=ada).json()
    db.set_trace_callback(None)
    assert len(orders[0]["lines"]) == 40
    assert len(queries) <= 10, f"{len(queries)} queries for 40 products"
