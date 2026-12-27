import random
import re
from datetime import UTC, datetime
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


def test_the_link_still_works(shop):
    shop.ask()
    assert shop.confirm(shop.token(), "new-password").status_code == 204
    assert shop.password_is("new-password")


def test_the_answer_does_not_tell_who_is_a_customer(shop):
    known, unknown = shop.ask(), shop.ask("nobody@example.com")
    assert (known.status_code, known.content) == (unknown.status_code, unknown.content)


def test_a_link_works_only_once(shop):
    shop.ask()
    shop.confirm(shop.token(), "new-password")
    assert 400 <= shop.confirm(shop.token(), "third-password").status_code < 500
    assert shop.password_is("new-password")


def test_nobody_can_work_out_the_token(shop):
    """The same customer at the same moment, with ordinary random numbers that repeat."""
    tokens = []
    for old_password in ("one", "two"):
        other = Shop(old_password)
        random.seed(1)
        other.ask()
        tokens.append(other.token())
    assert tokens[0] != tokens[1]
    assert min(len(t) for t in tokens) >= 16
