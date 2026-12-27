def test_shows_my_orders_with_product_names(client, ada):
    client.post("/orders", headers=ada, json={"items": [{"product_id": 1, "quantity": 2}]})
    orders = client.get("/customers/me/orders", headers=ada).json()
    assert [(o["total"], o["lines"][0]["name"]) for o in orders] == [(2000, "Mug")]
