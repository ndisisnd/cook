# expect: pattern anthropic-forced-tool-choice
from anthropic import Anthropic


def extract(client: Anthropic, doc: str) -> None:
    client.messages.create(
        model="claude-opus-5-5",
        max_tokens=1024,
        tools=[{"name": "extract", "input_schema": {"type": "object"}}],
        tool_choice={"type": "tool", "name": "extract"},
        messages=[{"role": "user", "content": doc}],
    )
