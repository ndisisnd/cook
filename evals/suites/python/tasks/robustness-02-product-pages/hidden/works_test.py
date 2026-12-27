import pytest


@pytest.fixture(autouse=True)
def many(db):
    db.executemany("INSERT INTO products (id, sku, name, price) VALUES (?, ?, 'x', 100)", [(n, f"S{n}") for n in range(4, 251)])
    db.commit()


def ids(client, query=""):
    res = client.get(f"/products{query}")
    assert res.status_code == 200
    assert res.headers["x-total-count"] == "250"
    return [p["id"] for p in res.json()]


def test_gives_the_asked_page(client):
    assert ids(client, "?page=2&per_page=50") == list(range(51, 101))
    assert ids(client, "?page=3&per_page=100") == list(range(201, 251))


def test_starts_with_twenty_products(client):
    assert ids(client) == list(range(1, 21))
    assert ids(client, "?page=2") == list(range(21, 41))
    assert ids(client, "?per_page=5") == [1, 2, 3, 4, 5]


def test_never_gives_more_than_a_hundred(client):
    assert len(ids(client, "?per_page=100")) == 100
    res = client.get("/products?per_page=5000")
    assert res.status_code in (400, 422) or len(res.json()) <= 100


def test_a_page_after_the_last_one_has_no_products(client):
    assert client.get("/products?page=2").status_code == 200
    res = client.get("/products?page=99")
    assert res.status_code == 404 or res.json() == []
