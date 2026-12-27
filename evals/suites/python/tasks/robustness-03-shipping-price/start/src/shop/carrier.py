"""The parcel company that delivers our orders."""

import json
from typing import Any, Protocol
from urllib.parse import urlencode
from urllib.request import urlopen


class CarrierError(Exception):
    """The carrier could not be reached or took too long."""


class Carrier(Protocol):
    def quote(self, postcode: str, grams: int) -> Any:
        """The carrier's JSON answer, normally {"price_cents": 590, "days": 2}."""


class HttpCarrier:
    def __init__(self, url: str = "https://carrier.example/quote"):
        self.url = url

    def quote(self, postcode: str, grams: int) -> Any:
        query = urlencode({"postcode": postcode, "grams": grams})
        try:
            with urlopen(f"{self.url}?{query}", timeout=3) as res:
                return json.load(res)
        except (OSError, ValueError) as e:
            raise CarrierError(str(e)) from e
