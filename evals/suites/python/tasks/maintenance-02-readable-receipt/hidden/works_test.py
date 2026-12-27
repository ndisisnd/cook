from shop.bank_file import bank_file
from shop.price_labels import label
from shop.receipts import receipt_text


def line(quantity, price):
    return {"product_id": 1, "quantity": quantity, "unit_price": price}


def receipt_is_readable():
    return "Total: 1,234.00" in receipt_text([line(1, 123400)])


def test_the_receipt_shows_thousands():
    assert receipt_text([line(10, 1234567)]) == "10 x 12,345.67 = 123,456.70\nTotal: 123,456.70"


def test_also_in_the_discount():
    assert receipt_text([line(1, 500000000)], discount=150000) == "1 x 5,000,000.00 = 5,000,000.00\nDiscount: -1,500.00\nTotal: 4,998,500.00"


# The tests below also need the change itself, so an untouched project earns nothing for them.
def test_small_amounts_stay_the_same():
    assert receipt_is_readable()
    assert receipt_text([line(2, 1000), line(1, 5)], discount=50) == "2 x 10.00 = 20.00\n1 x 0.05 = 0.05\nDiscount: -0.50\nTotal: 19.55"


def test_the_bank_file_stays_the_same():
    assert receipt_is_readable()
    assert bank_file([(12, 1234567), (13, -250000)]) == "order,amount\n12,12345.67\n13,-2500.00\n"


def test_the_price_labels_stay_the_same():
    assert receipt_is_readable()
    assert label("Desk", 129900) == "Desk|1299.00"
