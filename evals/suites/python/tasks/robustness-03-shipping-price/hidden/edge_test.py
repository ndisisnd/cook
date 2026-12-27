import pytest
from fastapi.testclient import TestClient

from shop.main import create_app


class FakeCarrier:
    def __init__(self, answer):
        self.answer = answer
        self.asked = []

    def quote(self, postcode, grams):
        self.asked.append((postcode, grams))
        if isinstance(self.answer, Exception):
            raise self.answer
        return self.answer


def ask(db, carrier):
    client = TestClient(create_app(db, carrier=carrier), raise_server_exceptions=False)
    return client.get("/shipping", params={"postcode": "1012AB", "grams": 500})


@pytest.mark.parametrize("answer", [
    {"error": "try again later"},
    {"price_cents": None, "days": 2},
    {"price_cents": "n/a", "days": 2},
    {"price_cents": -590, "days": 2},
    None,
])
def test_an_answer_without_a_usable_price_means_the_flat_rate(db, answer):
    res = ask(db, FakeCarrier(answer))
    assert res.status_code == 200
    assert res.json() == {"price": 790, "days": None}
