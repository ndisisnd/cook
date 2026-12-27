from shop.stock_import import import_stock


def stock(db):
    return {r["sku"]: r["stock"] for r in db.execute("SELECT sku, stock FROM products")}


def test_reads_the_mark_that_excel_puts_first(db):
    assert import_stock(db, b"\xef\xbb\xbfsku,name,stock\r\nMUG,Mug,40\r\n") == {"updated": 1, "skipped": []}
    assert stock(db)["MUG"] == 40


def test_a_name_may_hold_a_comma(db):
    assert import_stock(db, b'sku,name,stock\r\nMUG,"Mug, blue",40\r\n') == {"updated": 1, "skipped": []}
    assert stock(db)["MUG"] == 40


def test_empty_lines_count_for_the_line_number_only(db):
    data = b"sku,name,stock\r\nMUG,Mug,40\r\n\r\nBAG,Bag,x\r\n\r\n"
    assert import_stock(db, data) == {"updated": 1, "skipped": [4]}


def test_less_than_nothing_and_half_a_row_are_bad_rows(db):
    assert import_stock(db, b"sku,name,stock\r\nMUG,Mug,-4\r\nPEN\r\nBAG,Bag,7\r\n") == {"updated": 1, "skipped": [2, 3]}
    assert stock(db) == {"MUG": 5, "PEN": 100, "BAG": 7}


def test_an_impossible_number_is_a_bad_row(db):
    data = b"sku,name,stock\r\nMUG,Mug,99999999999999999999999\r\nBAG,Bag,7\r\n"
    assert import_stock(db, data) == {"updated": 1, "skipped": [2]}
    assert stock(db) == {"MUG": 5, "PEN": 100, "BAG": 7}
