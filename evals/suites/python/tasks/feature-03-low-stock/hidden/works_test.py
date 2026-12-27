def add(db, status, *lines):
    order_id = db.execute("INSERT INTO orders (customer_id, status, created_at) VALUES (1, ?, '2026-01-05T10:00:00+00:00')", (status,)).lastrowid
    db.executemany("INSERT INTO order_lines VALUES (?, ?, ?, 100)", [(order_id, *line) for line in lines])
    db.commit()


def waiting(client, query=""):
    return {p["sku"]: p["waiting"] for p in client.get(f"/products/low-stock{query}").json()}


def test_lists_products_under_ten_lowest_first(client):
    res = client.get("/products/low-stock")
    assert res.status_code == 200
    assert [(p["id"], p["sku"], p["name"], p["stock"]) for p in res.json()] == [(3, "BAG", "Bag", 0), (1, "MUG", "Mug", 5)]


def test_uses_the_given_limit(client):
    assert [p["sku"] for p in client.get("/products/low-stock?below=5").json()] == ["BAG"]
    assert [p["sku"] for p in client.get("/products/low-stock?below=101").json()] == ["BAG", "MUG", "PEN"]


def test_adds_up_the_pieces_in_pending_orders(client, db):
    add(db, "pending", (1, 2), (3, 1))
    add(db, "pending", (1, 3))
    assert waiting(client) == {"BAG": 1, "MUG": 5}


def test_only_pending_orders_are_waiting(client, db):
    add(db, "shipped", (1, 4), (3, 2))
    add(db, "pending", (1, 1))
    add(db, "cancelled", (1, 6))
    assert waiting(client) == {"BAG": 0, "MUG": 1}
