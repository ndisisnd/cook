def test_lists_categories(client, db):
    db.execute("INSERT INTO categories (id, name) VALUES (1, 'Kitchen')")
    assert client.get("/categories").json() == [{"id": 1, "name": "Kitchen", "parent_id": None}]
