# expect: lint ASYNC251
import time


async def wait() -> None:
    time.sleep(1)
