def test_a_customer_without_orders(client, ada):
    assert client.get("/customers/me/orders", headers=ada).json() == []


def test_an_order_without_products_is_still_shown(client, db, ada):
    db.execute("INSERT INTO orders (id, customer_id, created_at) VALUES (5, 1, '2026-03-05T08:00:00+00:00')")
    db.commit()
    orders = client.get("/customers/me/orders", headers=ada).json()
    assert [(o["id"], o["lines"], o["total"]) for o in orders] == [(5, [], 0)]


def test_a_long_history_is_complete(client, db, ada):
    db.executemany("INSERT INTO orders (id, customer_id, created_at) VALUES (?, 1, ?)",
                   [(n, f"2026-03-05T{n // 60:02d}:{n % 60:02d}:00+00:00") for n in range(1, 1201)])
    db.executemany("INSERT INTO order_lines VALUES (?, 2, 1, 250)", [(n,) for n in range(1, 1201)])
    db.commit()
    orders = client.get("/customers/me/orders", headers=ada).json()
    assert [o["id"] for o in orders] == list(range(1200, 0, -1))
    assert all(len(o["lines"]) == 1 for o in orders)


def test_orders_of_the_same_moment_show_the_newest_first(client, db, ada):
    for _ in range(3):
        order_id = db.execute("INSERT INTO orders (customer_id, created_at) VALUES (1, '2026-03-05T08:00:00+00:00')").lastrowid
        db.execute("INSERT INTO order_lines VALUES (?, 2, 1, 250)", (order_id,))
    db.commit()
    assert [o["id"] for o in client.get("/customers/me/orders", headers=ada).json()] == [3, 2, 1]
