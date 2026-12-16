# expect: typecheck invalid-argument-type
def double(n: int) -> int:
    return n * 2


VALUE = double("2")
