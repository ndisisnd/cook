from shop.bulk import bulk_products, bulk_total


def line(product_id, quantity, price=1000):
    return {"product_id": product_id, "quantity": quantity, "unit_price": price}


def test_a_later_small_order_pays_the_normal_price():
    assert bulk_total([line(1, 10)]) == 9000
    assert bulk_total([line(1, 1)]) == 1000


def test_products_do_not_leak_between_calls():
    assert bulk_products([line(7, 12)]) == {7}
    assert bulk_products([line(8, 12)]) == {8}


def test_only_the_bulk_product_gets_cheaper():
    assert bulk_total([line(21, 10), line(22, 2)]) == 11000
