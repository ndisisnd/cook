# expect: pattern no-asyncio-run-in-tests
import asyncio


async def one() -> int:
    return 1


def test_one():
    assert asyncio.run(one()) == 1
