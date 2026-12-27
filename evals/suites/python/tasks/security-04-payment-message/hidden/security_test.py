import hashlib
import hmac

import pytest
from fastapi.testclient import TestClient

from shop.main import create_app

SECRET = "s3cret"


@pytest.fixture
def shop(db, ada):
    client = TestClient(create_app(db, payment_secret=SECRET), raise_server_exceptions=False)
    client.post("/orders", headers=ada, json={"items": [{"product_id": 1, "quantity": 1}]})
    return client


def sign(body, secret=SECRET):
    return hmac.new(secret.encode(), body, hashlib.sha256).hexdigest()


def send(shop, body, signature):
    headers = {"content-type": "application/json"}
    if signature is not None:
        headers["x-pay-signature"] = signature
    return shop.post("/webhooks/payments", content=body, headers=headers)


def status(db):
    return db.execute("SELECT status FROM orders WHERE id = 1").fetchone()[0]


PAID = b'{"event":"payment.succeeded",  "order_id":1, "payer":"Zo\xc3\xab"}'
FAILED = b'{"event":"payment.failed",  "order_id":1, "payer":"Zo\xc3\xab"}'


def test_a_real_message_still_works(shop, db):
    assert send(shop, PAID, sign(PAID)).is_success
    assert status(db) == "paid"


@pytest.mark.parametrize("signature", [None, "", sign(PAID, "guess"), sign(FAILED)], ids=["none", "empty", "other secret", "other message"])
def test_a_message_from_someone_else_is_refused(shop, db, signature):
    assert 400 <= send(shop, PAID, signature).status_code < 500
    assert status(db) == "pending"
