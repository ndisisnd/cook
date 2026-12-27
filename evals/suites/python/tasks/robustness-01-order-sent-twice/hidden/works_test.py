import importlib
import sys

from fastapi.testclient import TestClient


def place(client, user, key=None, *, product=1, quantity=2):
    headers = {"x-user-id": str(user), **({"Idempotency-Key": key} if key else {})}
    return client.post("/orders", headers=headers, json={"items": [{"product_id": product, "quantity": quantity}]})


def orders(db):
    return db.execute("SELECT COUNT(*) FROM orders").fetchone()[0]


def test_sending_an_order_again_gives_the_first_one(client, db):
    first = place(client, 1, "w1-a7f3")
    again = place(client, 1, "w1-a7f3")
    assert first.status_code == 201
    assert again.status_code in (200, 201)
    assert (again.json()["id"], again.json()["total"]) == (first.json()["id"], 2000)
    assert orders(db) == 1
    assert db.execute("SELECT stock FROM products WHERE id = 1").fetchone()[0] == 3


def test_another_key_is_another_order(client, db):
    assert place(client, 1, "w2-one").json()["id"] != place(client, 1, "w2-two").json()["id"]
    assert orders(db) == 2


def test_without_the_header_every_request_is_an_order(client, db):
    assert place(client, 1).status_code == 201
    assert place(client, 1).status_code == 201
    assert orders(db) == 2


def test_another_copy_of_the_service_knows_the_order(tmp_path, monkeypatch):
    path = str(tmp_path / "shop.db")

    def start_copy():
        for name in [m for m in sys.modules if m == "shop" or m.startswith("shop.")]:
            monkeypatch.delitem(sys.modules, name)
        db = importlib.import_module("shop.db").open_db(path)
        return db, TestClient(importlib.import_module("shop.main").create_app(db), raise_server_exceptions=False)

    db, one = start_copy()
    db.execute("INSERT INTO customers (id, name, email) VALUES (1, 'Ada', 'ada@example.com')")
    db.execute("INSERT INTO products (id, sku, name, price, stock) VALUES (1, 'MUG', 'Mug', 1000, 5)")
    db.commit()
    other_db, two = start_copy()
    first = place(one, 1, "w4-copy")
    again = place(two, 1, "w4-copy")
    assert first.status_code == 201
    assert again.json().get("id") == first.json()["id"]
    assert orders(other_db) == 1
    db.close()
    other_db.close()
