import json

import httpx2
import pytest
from anthropic import Anthropic
from pydantic import SecretStr

from app.ai import make_client, summarize
from app.settings import Settings


def fake_client(stop_reason: str) -> Anthropic:
    def handler(request: httpx2.Request) -> httpx2.Response:
        body = json.loads(request.content)
        assert "temperature" not in body
        message = {
            "id": "msg_1",
            "type": "message",
            "role": "assistant",
            "model": body["model"],
            "content": [
                {"type": "text", "text": json.dumps({"title": "T", "points": ["a"]})}
            ],
            "stop_reason": stop_reason,
            "stop_sequence": None,
            "usage": {
                "input_tokens": 10,
                "output_tokens": 5,
                "cache_creation_input_tokens": 0,
                "cache_read_input_tokens": 0,
            },
        }
        return httpx2.Response(200, json=message, headers={"request-id": "req_1"})

    return Anthropic(
        api_key="test",
        http_client=httpx2.Client(transport=httpx2.MockTransport(handler)),
    )


def test_summarize_parses_output() -> None:
    summary = summarize(fake_client("end_turn"), "claude-opus-5-5", "text")
    assert summary is not None
    assert summary.points == ["a"]


def test_summarize_stops_on_max_tokens() -> None:
    assert summarize(fake_client("max_tokens"), "claude-opus-5-5", "text") is None


def test_make_client_uses_settings(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("ANTHROPIC_API_KEY", "test")
    client = make_client(Settings(jwt_key=SecretStr("k"), claude_max_retries=1))
    assert client.max_retries == 1
