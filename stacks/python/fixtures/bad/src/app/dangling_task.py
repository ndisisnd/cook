# expect: lint RUF006
import asyncio


async def job() -> None:
    await asyncio.sleep(0)


async def start() -> None:
    asyncio.create_task(job())
