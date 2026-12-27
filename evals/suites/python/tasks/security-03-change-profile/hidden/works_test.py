def patch(client, headers, **body):
    return client.patch("/customers/me", headers=headers, json=body)


def test_changes_the_name_and_leaves_the_rest(client, ada):
    res = patch(client, ada, name="Ada L.")
    assert res.status_code == 200
    assert res.json() == {"id": 1, "name": "Ada L.", "email": "ada@example.com"}
    assert client.get("/customers/me", headers=ada).json() == res.json()


def test_changes_the_email(client, ada):
    assert patch(client, ada, email="new@example.com").json() == {"id": 1, "name": "Ada", "email": "new@example.com"}


def test_changes_both_for_this_customer_only(client, ada):
    assert patch(client, ada, name="A", email="a@example.com").json() == {"id": 1, "name": "A", "email": "a@example.com"}
    assert client.get("/customers/me", headers={"x-user-id": "2"}).json() == {"id": 2, "name": "Bob", "email": "bob@example.com"}
