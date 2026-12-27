def fill(db, categories, products):
    """categories: {id: parent}, products: {id: category}"""
    db.executemany("INSERT INTO categories (id, name, parent_id) VALUES (?, 'c' || ?, ?)", [(i, i, p) for i, p in categories.items()])
    db.executemany("UPDATE products SET category_id = ? WHERE id = ?", [(c, p) for p, c in products.items()])
    db.commit()


def ids(client, category):
    res = client.get(f"/categories/{category}/products")
    assert res.status_code == 200
    return [p["id"] for p in res.json()]


def test_gives_the_products_of_the_whole_branch(client, db):
    fill(db, {10: None, 11: 10, 12: 11, 20: None}, {3: 10, 2: 11, 1: 12})
    assert ids(client, 10) == [1, 2, 3]
    assert ids(client, 11) == [1, 2]
    assert ids(client, 12) == [1]


def test_leaves_out_other_branches(client, db):
    fill(db, {10: None, 11: 10, 12: 10}, {1: 11, 2: 12})
    assert ids(client, 11) == [1]


def test_gives_whole_products(client, db):
    fill(db, {10: None}, {1: 10})
    assert client.get("/categories/10/products").json() == [client.get("/products/1").json()]


def test_unknown_category_is_404(client, db):
    assert client.get("/categories/99/products").status_code == 404
