def format_money(cents: int) -> str:
    """123456 becomes 1234.56."""
    sign = "-" if cents < 0 else ""
    return f"{sign}{abs(cents) // 100}.{abs(cents) % 100:02d}"
