# cook python stack 0.4.0. Installed by copy. Protected: add project fixtures in tests/<area>/conftest.py.
import pytest


@pytest.fixture
def anyio_backend() -> str:
    return "asyncio"
