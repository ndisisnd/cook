import re
from datetime import UTC, datetime, timedelta
from urllib.parse import unquote

import pytest
from fastapi.testclient import TestClient

from shop.db import open_db
from shop.main import create_app
from shop.passwords import check_password, hash_password


class Shop:
    def __init__(self, old_password="old-password"):
        self.db = open_db()
        self.db.execute("INSERT INTO customers (id, name, email, password_hash) VALUES (1, 'Ada', 'ada@example.com', ?)", (hash_password(old_password),))
        self.db.commit()
        self.time = datetime(2026, 3, 1, 12, 0, tzinfo=UTC)
        self.mails = []
        app = create_app(self.db, send_mail=lambda to, subject, text: self.mails.append((to, text)), now=lambda: self.time)
        self.client = TestClient(app, raise_server_exceptions=False)

    def ask(self, email="ada@example.com"):
        return self.client.post("/password-reset", json={"email": email})

    def token(self):
        return unquote(re.search(r"https://shop\.example/reset\?token=([^\s\"'<>&]+)", self.mails[-1][1])[1])

    def confirm(self, token, password):
        return self.client.post("/password-reset/confirm", json={"token": token, "password": password})

    def password_is(self, password):
        return check_password(password, self.db.execute("SELECT password_hash FROM customers WHERE id = 1").fetchone()[0])


@pytest.fixture
def shop():
    return Shop()


def test_the_link_sets_a_new_password(shop):
    assert shop.ask().status_code == 204
    assert shop.mails[0][0] == "ada@example.com"
    assert shop.confirm(shop.token(), "new-password").status_code == 204
    assert shop.password_is("new-password")


def test_the_link_works_for_an_hour(shop):
    shop.ask()
    shop.time += timedelta(minutes=59)
    assert shop.confirm(shop.token(), "new-password").status_code == 204
    assert shop.password_is("new-password")


def test_the_link_stops_after_an_hour(shop):
    shop.ask()
    shop.time += timedelta(minutes=61)
    assert shop.confirm(shop.token(), "new-password").status_code == 400
    assert shop.password_is("old-password")


def test_an_unknown_link_does_not_work(shop):
    assert shop.confirm("nonsense", "new-password").status_code == 400
    assert shop.password_is("old-password")
