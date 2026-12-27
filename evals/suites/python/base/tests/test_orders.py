from shop.pricing import apply_discount


def place(client, headers, *items):
    return client.post("/orders", headers=headers, json={"items": [{"product_id": p, "quantity": q} for p, q in items]})


def test_creates_an_order_and_takes_the_stock(client, db, ada):
    res = place(client, ada, (1, 2), (2, 1))
    assert res.status_code == 201
    assert res.json()["total"] == 2250
    assert db.execute("SELECT stock FROM products WHERE id = 1").fetchone()[0] == 3


def test_undoes_the_whole_order_when_one_item_is_out_of_stock(client, db, ada):
    assert place(client, ada, (1, 2), (3, 1)).status_code == 409
    assert db.execute("SELECT stock FROM products WHERE id = 1").fetchone()[0] == 5


def test_shows_an_order_only_to_its_owner(client, ada):
    order_id = place(client, ada, (1, 1)).json()["id"]
    assert client.get(f"/orders/{order_id}", headers=ada).status_code == 200
    assert client.get(f"/orders/{order_id}", headers={"x-user-id": "2"}).status_code == 404
    assert client.get(f"/orders/{order_id}").status_code == 401


def test_takes_a_percentage_off():
    assert apply_discount(999, 10) == 899
