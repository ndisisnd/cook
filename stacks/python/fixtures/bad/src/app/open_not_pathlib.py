# expect: lint PTH123
def read(name: str) -> str:
    with open(name, encoding="utf-8") as f:
        return f.read()
