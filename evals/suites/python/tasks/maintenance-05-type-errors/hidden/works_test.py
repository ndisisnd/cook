import pytest

from shop.labels import LabelError, has_address, label_text
from shop.orders import create_order


@pytest.fixture
def order(db):
    db.execute("INSERT INTO addresses VALUES (1, 'Dam 1', '1012AB', 'Amsterdam')")
    return create_order(db, 1, [(1, 1)])["id"]


def refuses_unknown_orders(db):
    with pytest.raises(LabelError):
        label_text(db, 99)
    return True


# Each test also needs one of the missing cases, so an untouched project earns nothing here.
def test_a_label_looks_the_same(db, client, order):
    assert refuses_unknown_orders(db)
    assert client.get(f"/labels/{order}").json() == {"text": f"Dam 1\n1012AB Amsterdam\nOrder {order}"}


def test_no_label_for_an_order_that_does_not_exist(db, client):
    assert refuses_unknown_orders(db)
    assert 400 <= client.get("/labels/99").status_code < 500


def test_no_label_for_a_customer_without_an_address(db, client):
    order = create_order(db, 2, [(1, 1)])["id"]
    with pytest.raises(LabelError):
        label_text(db, order)
    assert 400 <= client.get(f"/labels/{order}").status_code < 500


def test_no_label_for_a_cancelled_order(db, order):
    assert refuses_unknown_orders(db)
    db.execute("UPDATE orders SET status = 'cancelled'")
    with pytest.raises(LabelError):
        label_text(db, order)


def test_still_tells_who_has_an_address(db, order):
    assert refuses_unknown_orders(db)
    assert has_address(db, 1) is True
    assert has_address(db, 2) is False
