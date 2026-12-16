# expect: lint PERF401
def evens(items: list[int]) -> list[int]:
    out: list[int] = []
    for i in items:
        if i % 2 == 0:
            out.append(i)
    return out
