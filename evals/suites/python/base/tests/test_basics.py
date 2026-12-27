def test_lists_products(client):
    assert len(client.get("/products").json()) == 3


def test_unknown_product_is_404(client):
    assert client.get("/products/99").status_code == 404


def test_shows_my_own_details_without_the_password(client, ada):
    assert client.get("/customers/me", headers=ada).json() == {"id": 1, "name": "Ada", "email": "ada@example.com"}
