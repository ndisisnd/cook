# expect: typecheck possibly-unresolved-reference
def pick(flag: bool) -> int:
    if flag:
        value = 1
    return value
