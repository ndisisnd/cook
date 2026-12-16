# expect: lint SIM102
def both(a: bool, b: bool) -> bool:
    if a:
        if b:
            return True
    return False
