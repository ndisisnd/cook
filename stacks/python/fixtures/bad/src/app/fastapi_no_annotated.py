# expect: lint FAST002
from fastapi import Depends, FastAPI

app = FastAPI(max_body_size=1_048_576)


def get_user() -> str:
    return "ann"


@app.get("/me")
def me(user: str = Depends(get_user)) -> str:
    return user
