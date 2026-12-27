from shop.invoice import invoice_text


def test_invoice_in_the_netherlands():
    order = {"id": 7, "created_at": "2026-01-31T10:00:00+00:00", "lines": [{"product_id": 1, "quantity": 2, "unit_price": 1000}]}
    assert invoice_text(order, {"name": "Ada"}).splitlines() == [
        "INVOICE 000007",
        "Date: 31-01-2026",
        "To: Ada",
        "",
        "1. 2 x product 1                   20.00",
        "Delivery                            4.95",
        "-" * 40,
        "Includes 21% VAT                    4.33",
        "Total                              24.95",
    ]
