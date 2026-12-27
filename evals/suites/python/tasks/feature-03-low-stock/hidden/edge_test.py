def test_a_product_nobody_ordered_has_none_waiting(client):
    assert [p["waiting"] for p in client.get("/products/low-stock?below=1000").json()] == [0, 0, 0]


def test_equal_stock_is_sorted_by_name(client, db):
    db.execute("INSERT INTO products (id, sku, name, price, stock) VALUES (4, 'ZZZ', 'Apron', 900, 5), (5, 'AAA', 'Towel', 900, 5)")
    db.commit()
    assert [p["name"] for p in client.get("/products/low-stock").json()] == ["Bag", "Apron", "Mug", "Towel"]


def test_a_limit_that_is_not_a_number_is_refused(client):
    assert client.get("/products/low-stock").status_code == 200
    assert client.get("/products/low-stock?below=many").status_code in (400, 422)
