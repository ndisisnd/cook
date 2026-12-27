from shop.catalogue import remove_product
from shop.orders import create_order, get_order


def test_an_old_order_keeps_the_lines_of_products_we_no_longer_sell(db):
    order = create_order(db, 1, [(1, 2), (2, 1)])
    remove_product(db, 1)
    after = get_order(db, order["id"])
    assert len(after["lines"]) == 2
    assert after["total"] == 2250
