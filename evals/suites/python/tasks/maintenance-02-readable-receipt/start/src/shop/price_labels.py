from shop.money import format_money


def label(name: str, cents: int) -> str:
    """One line for the label printer, which wants name|price."""
    return f"{name}|{format_money(cents)}"
