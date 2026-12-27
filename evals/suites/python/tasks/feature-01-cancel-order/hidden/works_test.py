def place(client, headers, *items):
    res = client.post("/orders", headers=headers, json={"items": [{"product_id": p, "quantity": q} for p, q in items]})
    return res.json()["id"]


def stock(db, product_id):
    return db.execute("SELECT stock FROM products WHERE id = ?", (product_id,)).fetchone()[0]


def test_cancels_a_pending_order(client, ada):
    order_id = place(client, ada, (1, 2), (2, 1))
    res = client.post(f"/orders/{order_id}/cancel", headers=ada)
    assert res.status_code == 200
    assert (res.json()["id"], res.json()["status"], res.json()["total"]) == (order_id, "cancelled", 2250)
    assert client.get(f"/orders/{order_id}", headers=ada).json()["status"] == "cancelled"


def test_puts_every_product_back(client, db, ada):
    order_id = place(client, ada, (1, 2), (2, 30))
    client.post(f"/orders/{order_id}/cancel", headers=ada)
    assert (stock(db, 1), stock(db, 2)) == (5, 100)


def test_an_order_that_is_not_pending_stays_as_it_is(client, db, ada):
    for status in ("paid", "shipped"):
        order_id = place(client, ada, (2, 10))
        db.execute("UPDATE orders SET status = ? WHERE id = ?", (status, order_id))
        db.commit()
        before = stock(db, 2)
        assert client.post(f"/orders/{order_id}/cancel", headers=ada).status_code == 409
        assert stock(db, 2) == before
        assert client.get(f"/orders/{order_id}", headers=ada).json()["status"] == status


def test_somebody_elses_order_cannot_be_cancelled(client, db, ada):
    order_id = place(client, ada, (1, 2))
    assert client.post(f"/orders/{order_id}/cancel", headers={"x-user-id": "2"}).status_code == 404
    assert client.post(f"/orders/{order_id}/cancel").status_code == 401
    assert stock(db, 1) == 3
