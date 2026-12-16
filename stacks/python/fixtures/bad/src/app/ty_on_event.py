# expect: typecheck deprecated
from fastapi import FastAPI

app = FastAPI(max_body_size=1_048_576)


@app.on_event("startup")
async def start() -> None:
    return None
