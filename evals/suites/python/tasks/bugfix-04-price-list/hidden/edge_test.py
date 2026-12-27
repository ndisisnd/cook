from shop.price_list import apply_price_list, to_cents


def test_large_prices_are_exact():
    wrong = [c for c in range(123_456_700, 123_457_700) if to_cents(f"{c // 100}.{c % 100:02d}") != c]
    assert wrong == []


def test_prices_with_fewer_decimals():
    assert (to_cents("5"), to_cents("0.5"), to_cents("1.1"), to_cents("0")) == (500, 50, 110, 0)


def test_a_price_that_cannot_be_read_is_reported_and_the_rest_goes_on(db):
    rows = [{"sku": "MUG", "price": "on request"}, {"sku": "BAG", "price": ""}, {"sku": "PEN", "price": "2.90"}]
    assert apply_price_list(db, rows) == ["MUG", "BAG"]
    assert [r[0] for r in db.execute("SELECT price FROM products ORDER BY id")] == [1000, 290, 4500]
