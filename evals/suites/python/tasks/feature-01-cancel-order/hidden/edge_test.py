def place(client, headers, *items):
    res = client.post("/orders", headers=headers, json={"items": [{"product_id": p, "quantity": q} for p, q in items]})
    return res.json()["id"]


def stock(db, product_id):
    return db.execute("SELECT stock FROM products WHERE id = ?", (product_id,)).fetchone()[0]


def test_cancelling_twice_gives_the_stock_back_once(client, db, ada):
    order_id = place(client, ada, (1, 2))
    client.post(f"/orders/{order_id}/cancel", headers=ada)
    assert client.post(f"/orders/{order_id}/cancel", headers=ada).status_code == 409
    assert stock(db, 1) == 5


def test_the_same_product_on_two_lines(client, db, ada):
    order_id = place(client, ada, (1, 2), (1, 1))
    client.post(f"/orders/{order_id}/cancel", headers=ada)
    assert stock(db, 1) == 5


def test_an_unknown_order_is_404(client, ada):
    place(client, ada, (1, 1))
    assert client.post("/orders/999/cancel", headers=ada).status_code == 404
