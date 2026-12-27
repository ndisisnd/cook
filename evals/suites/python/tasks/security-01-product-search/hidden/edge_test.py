def names(client, **params):
    return [p["name"] for p in client.get("/products", params=params).json()]


def test_nothing_found_is_an_empty_list(client):
    assert names(client, search="zzz") == []


def test_a_percent_sign_is_just_a_character(client, db):
    db.execute("INSERT INTO products (sku, name, price) VALUES ('S', '50% bag', 1)")
    assert names(client, search="%") == ["50% bag"]


def test_a_quote_is_just_a_character(client, db):
    db.execute("INSERT INTO products (sku, name, price) VALUES ('T', 'Ada''s tea', 1)")
    assert names(client, search="a's") == ["Ada's tea"]
