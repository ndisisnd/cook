from shop.summary import day_summary


def test_adds_up_the_revenue_of_the_day(client, db, ada):
    res = client.post("/orders", headers=ada, json={"items": [{"product_id": 1, "quantity": 2}]})
    day = res.json()["created_at"][:10]
    assert day_summary(db, day)["revenue"] == 2000
