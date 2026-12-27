import pytest

from shop.deliveries import DeliveryError, book_delivery


def test_puts_a_delivery_in_stock(db):
    assert book_delivery(db, [("MUG", 20), ("BAG", 5)]) == 25
    assert db.execute("SELECT stock FROM products WHERE sku = 'MUG'").fetchone()[0] == 25


def test_refuses_an_unknown_sku(db):
    with pytest.raises(DeliveryError):
        book_delivery(db, [("MUGG", 20)])
