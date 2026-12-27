from shop.db import open_db
from shop.stock_import import import_stock


def stock(db):
    return {r["sku"]: r["stock"] for r in db.execute("SELECT sku, stock FROM products")}


def test_sets_the_stock(db):
    assert import_stock(db, b"sku,name,stock\r\nMUG,Mug,40\r\nBAG,Bag,0\r\n") == {"updated": 2, "skipped": []}
    assert stock(db) == {"MUG": 40, "PEN": 100, "BAG": 0}


def test_skips_what_it_cannot_use_and_goes_on(db):
    data = b"sku,name,stock\r\nMUG,Mug,many\r\nCUP,Cup,3\r\nBAG,Bag,7\r\n"
    assert import_stock(db, data) == {"updated": 1, "skipped": [2, 3]}
    assert stock(db) == {"MUG": 5, "PEN": 100, "BAG": 7}


def test_the_new_stock_is_saved(tmp_path):
    path = str(tmp_path / "shop.db")
    first = open_db(path)
    first.execute("INSERT INTO products (sku, name, price, stock) VALUES ('MUG', 'Mug', 1000, 5)")
    first.commit()
    import_stock(first, b"sku,name,stock\r\nMUG,Mug,9\r\n")
    second = open_db(path)
    assert stock(second) == {"MUG": 9}
    first.close()
    second.close()
