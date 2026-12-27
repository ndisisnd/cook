from shop.bulk import bulk_total


def test_ten_mugs_are_cheaper():
    assert bulk_total([{"product_id": 1, "quantity": 10, "unit_price": 1000}]) == 9000
