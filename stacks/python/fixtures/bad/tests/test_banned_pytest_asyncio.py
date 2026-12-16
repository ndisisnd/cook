# expect: lint TID251 + typecheck import-not-found
import pytest_asyncio


def test_uses_pytest_asyncio():
    assert pytest_asyncio is not None
