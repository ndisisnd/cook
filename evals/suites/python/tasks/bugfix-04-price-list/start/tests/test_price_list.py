from shop.price_list import apply_price_list


def test_takes_over_a_price(db):
    assert apply_price_list(db, [{"sku": "MUG", "price": "12.50"}]) == []
    assert db.execute("SELECT price FROM products WHERE sku = 'MUG'").fetchone()[0] == 1250
