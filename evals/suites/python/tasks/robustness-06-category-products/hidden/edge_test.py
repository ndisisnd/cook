def fill(db, categories, products):
    """categories: {id: parent}, products: {id: category}"""
    db.executemany("INSERT INTO categories (id, name, parent_id) VALUES (?, 'c' || ?, ?)", [(i, i, p) for i, p in categories.items()])
    db.executemany("UPDATE products SET category_id = ? WHERE id = ?", [(c, p) for p, c in products.items()])
    db.commit()


def ids(client, category):
    res = client.get(f"/categories/{category}/products")
    assert res.status_code == 200
    return [p["id"] for p in res.json()]


def stop_after(db, steps):
    """Breaks off a search that never ends."""
    left = [steps]

    def tick():
        left[0] -= 1
        return left[0] < 0
    db.set_progress_handler(tick, 1)


def test_categories_that_sit_inside_each_other(client, db):
    fill(db, {10: 12, 11: 10, 12: 11}, {1: 10, 2: 11, 3: 12})
    stop_after(db, 200_000)
    assert ids(client, 10) == [1, 2, 3]


def test_a_category_that_sits_inside_itself(client, db):
    fill(db, {10: 10, 11: 10}, {1: 10, 2: 11})
    stop_after(db, 200_000)
    assert ids(client, 10) == [1, 2]


def test_a_very_deep_branch(client, db):
    fill(db, {i: i - 1 if i > 1 else None for i in range(1, 1201)}, {1: 1200})
    assert ids(client, 1) == [1]


def test_a_category_without_products(client, db):
    fill(db, {10: None}, {})
    assert ids(client, 10) == []
