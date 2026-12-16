# expect: lint B904
def parse(text: str) -> int:
    try:
        return int(text)
    except ValueError:
        raise RuntimeError(text)
