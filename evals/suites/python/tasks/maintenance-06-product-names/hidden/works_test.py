import pytest

from shop.catalogue import remove_product


@pytest.fixture
def order(client, ada):
    items = [{"product_id": 1, "quantity": 2}, {"product_id": 2, "quantity": 1}]
    return client.post("/orders", headers=ada, json={"items": items}).json()["id"]


def show(client, headers, order):
    res = client.get(f"/orders/{order}", headers=headers)
    assert res.status_code == 200
    return res.json(), {line["product_id"]: line for line in res.json()["lines"]}


def test_every_line_has_a_name(client, ada, order):
    _, lines = show(client, ada, order)
    assert {i: line["name"] for i, line in lines.items()} == {1: "Mug", 2: "Pen"}


def test_the_rest_of_the_order_stays_the_same(client, ada, order):
    body, lines = show(client, ada, order)
    assert lines[1]["name"] == "Mug"   # an untouched project earns nothing here
    assert (body["id"], body["customer_id"], body["status"], body["total"]) == (order, 1, "pending", 2250)
    assert (lines[1]["quantity"], lines[1]["unit_price"]) == (2, 1000)


def test_an_order_with_a_product_we_no_longer_sell_keeps_its_lines(client, db, ada, order):
    remove_product(db, 1)
    _, lines = show(client, ada, order)
    assert (lines[1]["quantity"], lines[1]["unit_price"]) == (2, 1000)
    assert lines[2]["name"] == "Pen"


def test_and_keeps_its_total(client, db, ada, order):
    remove_product(db, 1)
    body, lines = show(client, ada, order)
    assert lines[2]["name"] == "Pen"
    assert body["total"] == 2250
