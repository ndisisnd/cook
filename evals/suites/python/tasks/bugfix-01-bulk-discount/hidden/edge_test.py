from shop.bulk import bulk_products, bulk_total


def test_an_empty_order_costs_nothing():
    assert bulk_total([]) == 0
    assert bulk_products([]) == set()


def test_changing_a_result_does_not_change_the_next_one():
    lines = [{"product_id": 31, "quantity": 10, "unit_price": 100}]
    bulk_products(lines).add(99)
    assert bulk_products(lines) == {31}
