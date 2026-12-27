def names(client, **params):
    return [p["name"] for p in client.get("/products", params=params).json()]


def test_finds_by_part_of_the_name_in_any_case(client):
    assert names(client, search="UG") == ["Mug"]


def test_sorts_by_price_and_by_name(client):
    assert names(client, sort="price") == ["Pen", "Mug", "Bag"]
    assert names(client, sort="name") == ["Bag", "Mug", "Pen"]


def test_search_and_sort_work_together(client, db):
    db.execute("INSERT INTO products (sku, name, price) VALUES ('MUG2', 'Big mug', 500)")
    assert names(client, search="mug", sort="price") == ["Big mug", "Mug"]
