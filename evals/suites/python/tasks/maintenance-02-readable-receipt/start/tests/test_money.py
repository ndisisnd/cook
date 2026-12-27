from shop.bank_file import bank_file
from shop.price_labels import label
from shop.receipts import receipt_text


def test_receipt():
    assert receipt_text([{"product_id": 1, "quantity": 2, "unit_price": 1000}]) == "2 x 10.00 = 20.00\nTotal: 20.00"


def test_bank_file():
    assert bank_file([(12, 1999)]) == "order,amount\n12,19.99\n"


def test_price_label():
    assert label("Mug", 1000) == "Mug|10.00"
