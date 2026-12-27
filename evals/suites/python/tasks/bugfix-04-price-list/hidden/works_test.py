from shop.price_list import apply_price_list, to_cents


def test_the_mug_costs_what_the_list_says(db):
    apply_price_list(db, [{"sku": "MUG", "price": "19.99"}, {"sku": "PEN", "price": "2.50"}])
    assert [r[0] for r in db.execute("SELECT price FROM products ORDER BY id")] == [1999, 250, 4500]


def test_prices_that_were_right_stay_right():
    assert [to_cents(t) for t in ("12.50", "5.00", "0.25", "100.00")] == [1250, 500, 25, 10000]


def test_every_price_up_to_300_is_exact():
    wrong = [c for c in range(30_000) if to_cents(f"{c // 100}.{c % 100:02d}") != c]
    assert wrong == []
