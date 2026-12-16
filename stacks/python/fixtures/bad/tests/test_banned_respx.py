# expect: lint TID251 + typecheck import-not-found
import respx


def test_uses_respx():
    assert respx is not None
