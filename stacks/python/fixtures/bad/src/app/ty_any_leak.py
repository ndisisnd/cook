# expect: typecheck unsound-return
import json


def count(text: str) -> int:
    return json.loads(text)
