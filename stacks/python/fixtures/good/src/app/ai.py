"""Claude calls: one configured client, structured output, usage logged."""

import logging

from anthropic import Anthropic
from pydantic import BaseModel

from app.settings import Settings

log = logging.getLogger(__name__)

SYSTEM = "Summarise the user's text as a title and up to five points."


class Summary(BaseModel):
    title: str
    points: list[str]


def make_client(settings: Settings) -> Anthropic:
    return Anthropic(
        timeout=settings.claude_timeout, max_retries=settings.claude_max_retries
    )


def summarize(client: Anthropic, model: str, text: str) -> Summary | None:
    response = client.messages.parse(
        model=model,
        max_tokens=2048,
        system=SYSTEM,
        messages=[{"role": "user", "content": text}],
        output_format=Summary,
    )
    usage = response.usage
    log.info(
        "claude call",
        extra={
            "model": model,
            "request_id": response._request_id,
            "input_tokens": usage.input_tokens,
            "output_tokens": usage.output_tokens,
            "cache_read_input_tokens": usage.cache_read_input_tokens,
            "cache_creation_input_tokens": usage.cache_creation_input_tokens,
        },
    )
    if response.stop_reason != "end_turn":
        return None
    return response.parsed_output
