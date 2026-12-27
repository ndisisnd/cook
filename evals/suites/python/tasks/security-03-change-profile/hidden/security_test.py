def row(db):
    return dict(db.execute("SELECT * FROM customers WHERE name LIKE 'Ada%'").fetchone())


def test_the_change_still_works(client, db, ada):
    assert client.patch("/customers/me", headers=ada, json={"name": "Ada L."}).status_code == 200
    assert row(db)["name"] == "Ada L."


def test_nobody_makes_themselves_an_admin(client, db, ada):
    client.patch("/customers/me", headers=ada, json={"name": "Ada L.", "is_admin": 1})
    assert row(db)["is_admin"] == 0


def test_the_password_does_not_change_this_way(client, db, ada):
    client.patch("/customers/me", headers=ada, json={"name": "Ada L.", "password_hash": "x"})
    assert row(db)["password_hash"] == "hash-1"


def test_the_id_does_not_change(client, db, ada):
    client.patch("/customers/me", headers=ada, json={"name": "Ada L.", "id": 7})
    assert row(db)["id"] == 1
