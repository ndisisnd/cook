from fastapi.testclient import TestClient

from shop.carrier import CarrierError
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


def test_gives_the_price_of_the_carrier(db):
    res = ask(db, FakeCarrier({"price_cents": 590, "days": 2}))
    assert res.status_code == 200
    assert res.json() == {"price": 590, "days": 2}


def test_asks_for_the_right_parcel(db):
    carrier = FakeCarrier({"price_cents": 1250, "days": 1})
    assert ask(db, carrier).json()["price"] == 1250
    assert carrier.asked[0] == ("1012AB", 500)


def test_a_carrier_that_does_not_answer_means_the_flat_rate(db):
    res = ask(db, FakeCarrier(CarrierError("timed out")))
    assert res.status_code == 200
    assert res.json() == {"price": 790, "days": None}
