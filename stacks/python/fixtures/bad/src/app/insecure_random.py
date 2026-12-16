# expect: lint S311
import random


def token() -> str:
    return str(random.randint(0, 999999))
