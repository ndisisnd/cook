import pytest


@pytest.fixture(autouse=True)
def many(db):
    db.executemany("INSERT INTO products (id, sku, name, price) VALUES (?, ?, 'x', 100)", [(n, f"S{n}") for n in range(4, 251)])
    db.commit()


def refused_or_short(client, query):
    """Refusing a strange number is fine, and so is a sensible page. An error or the whole list is not."""
    res = client.get(f"/products?{query}")
    return res.status_code in (400, 404, 422) or (res.status_code == 200 and len(res.json()) <= 100)


def test_negative_sizes_do_not_open_the_whole_list(client):
    assert len(client.get("/products").json()) == 20
    assert refused_or_short(client, "per_page=-1")
    assert refused_or_short(client, "page=2&per_page=-50")


def test_huge_numbers_are_not_a_server_error(client):
    assert len(client.get("/products").json()) == 20
    assert refused_or_short(client, "page=99999999999999999999999")
    assert refused_or_short(client, "per_page=99999999999999999999999")


def test_numbers_below_one_and_words(client):
    assert len(client.get("/products").json()) == 20
    for query in ("page=0", "page=-3", "per_page=0", "page=two", "page=1.5", "page="):
        assert refused_or_short(client, query), query
