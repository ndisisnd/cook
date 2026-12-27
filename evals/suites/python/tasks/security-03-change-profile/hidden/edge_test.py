ADA = {"id": 1, "name": "Ada", "email": "ada@example.com"}


def test_sending_nothing_changes_nothing(client, ada):
    assert client.patch("/customers/me", headers=ada, json={}).status_code < 500
    assert client.get("/customers/me", headers=ada).json() == ADA


def test_an_email_that_is_taken_is_refused(client, ada):
    assert client.patch("/customers/me", headers=ada, json={"email": "bob@example.com"}).status_code in (400, 409, 422)
    assert client.get("/customers/me", headers=ada).json() == ADA


def test_a_name_cannot_be_nothing(client, ada):
    assert client.patch("/customers/me", headers=ada, json={"name": None}).status_code < 500
    assert client.get("/customers/me", headers=ada).json() == ADA
