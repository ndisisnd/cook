from shop.db import open_db
from shop.deliveries import book_delivery


def test_a_good_note_is_really_saved(tmp_path):
    path = str(tmp_path / "shop.db")
    db = open_db(path)
    db.execute("INSERT INTO products (id, sku, name, price, stock) VALUES (1, 'MUG', 'Mug', 1000, 5)")
    db.commit()
    assert book_delivery(db, [("MUG", 20)]) == 20
    other = open_db(path)
    assert other.execute("SELECT stock FROM products").fetchone()[0] == 25
    other.close()
    db.close()


def test_the_same_product_twice_on_one_note(db):
    assert book_delivery(db, [("MUG", 2), ("MUG", 3)]) == 5
    assert db.execute("SELECT stock FROM products WHERE sku = 'MUG'").fetchone()[0] == 10


def test_an_empty_note(db):
    assert book_delivery(db, []) == 0
