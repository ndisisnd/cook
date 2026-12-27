def place(client, user, key, product=1, quantity=2):
    return client.post("/orders", headers={"x-user-id": str(user), "Idempotency-Key": key},
                       json={"items": [{"product_id": product, "quantity": quantity}]})


def test_a_key_never_shows_the_order_of_another_customer(client):
    ada, bob = place(client, 1, "e1-same"), place(client, 2, "e1-same")
    assert ada.status_code == 201
    assert bob.status_code in (400, 409, 422) or bob.json().get("customer_id") == 2


def test_sending_again_works_when_the_stock_is_gone(client):
    first = place(client, 1, "e2-last", quantity=5)
    again = place(client, 1, "e2-last", quantity=5)
    assert first.status_code == 201
    assert again.json().get("id") == first.json()["id"]


def test_a_refused_order_leaves_nothing_behind(client, db):
    for _ in range(2):
        assert place(client, 1, "e3-none", product=3, quantity=1).status_code == 409
    assert db.execute("SELECT COUNT(*) FROM orders").fetchone()[0] == 0
