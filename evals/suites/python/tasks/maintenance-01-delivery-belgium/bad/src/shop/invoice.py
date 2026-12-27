"""The invoice as text, for the PDF printer and the confirmation mail."""

VAT_PERCENT = 21
NEIGHBOURS = {"BE", "DE", "LU"}
WIDTH = 30


def euros(cents: int) -> str:
    return f"{cents // 100}.{cents % 100:02d}"


def amount_line(label: str, amount: str) -> str:
    return f"{label:<{WIDTH}}{amount:>10}"


def delivery_cost(subtotal: int, country: str) -> int:
    if country == "NL":
        return 0 if subtotal >= 5000 else 495
    if country in NEIGHBOURS:
        return 0 if subtotal >= 7500 else 895
    return 995 if subtotal >= 25000 else 1995


def included_vat(total: int) -> int:
    return (total * VAT_PERCENT + 60) // (100 + VAT_PERCENT)


def header(order: dict, customer: dict, vat_number: str | None) -> list[str]:
    year, month, day = order["created_at"][:10].split("-")
    lines = [f"INVOICE {order['id']:06d}", f"Date: {day}-{month}-{year}", f"To: {customer['name']}"]
    if vat_number:
        lines.append(f"VAT number: {vat_number.replace(' ', '').upper()}")
    return [*lines, ""]


def invoice_text(order: dict, customer: dict, country: str = "NL", vat_number: str | None = None, note: str | None = None) -> str:
    out = header(order, customer, vat_number)

    subtotal = 0
    for number, line in enumerate(order["lines"], start=1):
        amount = line["quantity"] * line["unit_price"]
        subtotal += amount
        out.append(amount_line(f"{number}. {line['quantity']} x product {line['product_id']}", euros(amount)))

    delivery = delivery_cost(subtotal, country)
    out.append(amount_line("Delivery", euros(delivery) if delivery else "free"))
    out.append("-" * 40)

    total = subtotal + delivery
    vat = included_vat(total)
    if vat_number and country != "NL":
        total -= vat
        out.append(amount_line("VAT reverse charged", euros(0)))
    else:
        out.append(amount_line("Includes 21% VAT", euros(vat)))
    out.append(amount_line("Total", euros(total)))

    if note:
        out.append("")
        out.extend(f"> {part.strip()}" for part in note.splitlines() if part.strip())
    return "\n".join(out)
