import time
from collections.abc import Iterator

import jwt
import pytest
from fastapi.testclient import TestClient
from pydantic import SecretStr

from app.api import create_app
from app.settings import Settings

KEY = "test-signing-key-that-is-long-enough-for-hs256"


@pytest.fixture
def client() -> Iterator[TestClient]:
    settings = Settings(
        jwt_key=SecretStr(KEY), allowed_origins=("https://app.example",)
    )
    with TestClient(create_app(settings)) as c:
        yield c


def auth(sub: str) -> dict[str, str]:
    now = int(time.time())
    claims = {
        "sub": sub,
        "aud": "app",
        "iss": "https://auth.example",
        "iat": now,
        "exp": now + 60,
    }
    return {"Authorization": f"Bearer {jwt.encode(claims, KEY, algorithm='HS256')}"}


@pytest.mark.criterion(id="ITEMS-1.1")
def test_owner_reads_own_item(client: TestClient) -> None:
    created = client.post("/items", json={"name": "pen"}, headers=auth("ann"))
    assert created.status_code == 201
    item_id = created.json()["id"]
    assert client.get(f"/items/{item_id}", headers=auth("ann")).json() == {
        "id": item_id,
        "name": "pen",
    }
    assert client.get("/items", headers=auth("ann")).json() == [
        {"id": item_id, "name": "pen"}
    ]


def test_other_user_gets_404(client: TestClient) -> None:
    item_id = client.post("/items", json={"name": "pen"}, headers=auth("ann")).json()[
        "id"
    ]
    assert client.get(f"/items/{item_id}", headers=auth("bob")).status_code == 404


def test_unknown_field_rejected_without_echo(client: TestClient) -> None:
    response = client.post(
        "/items", json={"name": "pen", "owner_id": "x"}, headers=auth("ann")
    )
    assert response.status_code == 422
    assert '"input"' not in response.text


def test_bad_token_is_401(client: TestClient) -> None:
    assert (
        client.get("/items", headers={"Authorization": "Bearer nope"}).status_code
        == 401
    )


def test_limit_is_capped(client: TestClient) -> None:
    assert client.get("/items?limit=1000", headers=auth("ann")).status_code == 422
