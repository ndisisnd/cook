# pyright: strict


def size(n: int) -> int:
    return n + 1  # pyright: ignore[reportReturnType]  # the correct pyright form must pass
