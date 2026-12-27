from shop.labels import has_address, label_text
from shop.orders import create_order


def test_label(db):
    db.execute("INSERT INTO addresses VALUES (1, 'Dam 1', '1012AB', 'Amsterdam')")
    order = create_order(db, 1, [(1, 1)])
    assert label_text(db, order["id"]) == "Dam 1\n1012AB Amsterdam\nOrder 1"


def test_has_address(db):
    assert not has_address(db, 1)
