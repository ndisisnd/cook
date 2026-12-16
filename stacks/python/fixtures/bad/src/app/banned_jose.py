# expect: lint TID251 + typecheck import-not-found
from jose import jwt


def read(token: str, key: str) -> object:
    return jwt.decode(token, key, algorithms=["HS256"])
