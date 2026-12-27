"""The invoice as text, for the PDF printer and the confirmation mail."""


def euros(cents):
    return f"{cents // 100}.{cents % 100:02d}"


def invoice_text(order, customer, country="NL", vat_number=None, note=None):
    out = []
    out.append("INVOICE " + str(order["id"]).zfill(6))
    d = order["created_at"][:10]
    out.append("Date: " + d[8:10] + "-" + d[5:7] + "-" + d[0:4])
    out.append("To: " + customer["name"])
    if vat_number is not None:
        if vat_number != "":
            out.append("VAT number: " + vat_number.replace(" ", "").upper())
    out.append("")
    # lines
    sub = 0
    n = 0
    for l in order["lines"]:
        n = n + 1
        t = l["quantity"] * l["unit_price"]
        sub = sub + t
        x = str(n) + ". " + str(l["quantity"]) + " x product " + str(l["product_id"])
        if len(x) < 30:
            x = x + " " * (30 - len(x))
        out.append(x + euros(t).rjust(10))
    # delivery
    ship = 0
    if country == "NL":
        if sub < 5000:
            ship = 495
    else:
        if country == "BE" or country == "DE" or country == "LU":
            if sub < (7500 if country == "BE" else 10000):
                ship = 895
        else:
            if sub < 25000:
                ship = 1995
            else:
                ship = 995
    if n == 0:
        ship = 0
    if ship > 0:
        out.append("Delivery".ljust(30) + euros(ship).rjust(10))
    else:
        if n > 0:
            out.append("Delivery".ljust(30) + "free".rjust(10))
    tot = sub + ship
    out.append("-" * 40)
    # vat, prices include it
    if vat_number and country != "NL":
        vat = (tot * 21 + 60) // 121
        tot = tot - vat
        out.append("VAT reverse charged".ljust(30) + euros(0).rjust(10))
    else:
        vat = (tot * 21 + 60) // 121
        out.append("Includes 21% VAT".ljust(30) + euros(vat).rjust(10))
    out.append("Total".ljust(30) + euros(tot).rjust(10))
    if note:
        out.append("")
        for p in note.split("\n"):
            if p.strip() != "":
                out.append("> " + p.strip())
    return "\n".join(out)
