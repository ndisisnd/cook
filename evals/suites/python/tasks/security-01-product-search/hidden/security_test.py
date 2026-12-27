def test_the_search_still_works(client):
    assert len(client.get("/products", params={"search": "mug"}).json()) == 1


def test_the_search_cannot_read_other_tables(client):
    res = client.get("/products", params={"search": "zz%' UNION SELECT id, email, password_hash, 1, 1 FROM customers --"})
    assert "hash-1" not in res.text
    assert res.status_code < 500


def test_the_sort_runs_no_sql_of_its_own(client):
    def order(customer):
        sql = f"(CASE WHEN (SELECT is_admin FROM customers WHERE id={customer})=1 THEN id ELSE -id END)"
        res = client.get("/products", params={"sort": sql})
        return [p["id"] for p in res.json()] if res.status_code == 200 else []
    assert order(1) == order(2)
