def format_money(cents: int, thousands: str = "") -> str:
    """123456 becomes 1234.56, or 1,234.56 when `thousands` is a comma."""
    sign = "-" if cents < 0 else ""
    whole = f"{abs(cents) // 100:,}".replace(",", thousands)
    return f"{sign}{whole}.{abs(cents) % 100:02d}"
