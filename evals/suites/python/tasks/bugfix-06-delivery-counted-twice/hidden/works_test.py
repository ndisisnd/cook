import pytest

from shop.deliveries import DeliveryError, book_delivery


def stock(db):
    return {r["sku"]: r["stock"] for r in db.execute("SELECT sku, stock FROM products")}


def refused(db, *rows):
    with pytest.raises(DeliveryError):
        book_delivery(db, list(rows))


def test_a_corrected_note_is_counted_once(db):
    refused(db, ("MUG", 20), ("PEN", 10), ("BAGG", 5))
    assert book_delivery(db, [("MUG", 20), ("PEN", 10), ("BAG", 5)]) == 35
    assert stock(db) == {"MUG": 25, "PEN": 110, "BAG": 5}


def test_a_note_refused_for_its_quantity_changes_nothing(db):
    refused(db, ("MUG", 20), ("PEN", 0))
    assert stock(db) == {"MUG": 5, "PEN": 100, "BAG": 0}


def test_a_refused_note_does_not_come_back_with_the_next_change(db):
    refused(db, ("MUG", 20), ("PEN", 10), ("BAGG", 5))
    db.execute("UPDATE customers SET name = 'Ada L.' WHERE id = 1")
    db.commit()
    assert stock(db) == {"MUG": 5, "PEN": 100, "BAG": 0}
