# expect: pattern suppression-needs-reason


def size(n: int) -> int:
    return n + 1  # pyright: ignore[reportReturnType]
