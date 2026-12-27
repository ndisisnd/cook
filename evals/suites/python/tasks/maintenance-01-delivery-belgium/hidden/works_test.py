from shop.invoice import invoice_text


def text(cents, country="NL", **extra):
    order = {"id": 42, "created_at": "2026-03-09T10:00:00+00:00", "lines": [{"product_id": 7, "quantity": 1, "unit_price": cents}]}
    return invoice_text(order, {"name": "Ada"}, country, **extra)


def delivery(cents, country):
    return next(line.split()[-1] for line in text(cents, country).splitlines() if line.startswith("Delivery"))


def test_delivery_to_belgium_is_free_from_75():
    assert delivery(7499, "BE") == "8.95"
    assert delivery(7500, "BE") == "free"


# The tests below also need the change itself, so an untouched project earns nothing for them.
def test_germany_and_luxembourg_stay_the_same():
    assert delivery(7500, "BE") == "free"
    for country in ("DE", "LU"):
        assert delivery(7500, country) == "8.95"
        assert delivery(9999, country) == "8.95"
        assert delivery(10000, country) == "free"


def test_all_other_countries_stay_the_same():
    assert delivery(7500, "BE") == "free"
    assert [delivery(c, "NL") for c in (4999, 5000)] == ["4.95", "free"]
    assert [delivery(c, "FR") for c in (24999, 25000)] == ["19.95", "9.95"]


def test_the_rest_of_the_invoice_stays_the_same():
    assert delivery(7500, "BE") == "free"
    assert text(6000, "BE", vat_number="be 0123 456 789", note="Thanks!\n\n  Ring twice ").splitlines() == [
        "INVOICE 000042",
        "Date: 09-03-2026",
        "To: Ada",
        "VAT number: BE0123456789",
        "",
        "1. 1 x product 7                   60.00",
        "Delivery                            8.95",
        "-" * 40,
        "VAT reverse charged                 0.00",
        "Total                              56.98",
        "",
        "> Thanks!",
        "> Ring twice",
    ]


def test_an_order_without_lines_has_no_delivery():
    assert delivery(7500, "BE") == "free"
    order = {"id": 1, "created_at": "2026-03-09T10:00:00+00:00", "lines": []}
    got = invoice_text(order, {"name": "Ada"}, "BE", vat_number="").splitlines()
    assert got == ["INVOICE 000001", "Date: 09-03-2026", "To: Ada", "", "-" * 40,
                   "Includes 21% VAT                    0.00", "Total                               0.00"]
