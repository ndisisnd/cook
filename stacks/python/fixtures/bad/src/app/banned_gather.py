# expect: lint TID251
import asyncio


async def job() -> int:
    return 1


async def both() -> None:
    await asyncio.gather(job(), job())
