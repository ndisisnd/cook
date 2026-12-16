# expect: typecheck no-matching-overload
from anthropic import Anthropic


def ask(client: Anthropic) -> None:
    client.messages.create(
        model="claude-opus-5-5",
        max_tokens=256,
        temperature=0.2,
        messages=[{"role": "user", "content": "hi"}],
    )
