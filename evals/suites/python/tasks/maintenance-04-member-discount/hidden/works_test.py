from shop.cart import cart_summary
from shop.checkout import amount_to_pay
from shop.points import points_earned
from shop.quotes import quote_text

LINES = [{"product_id": 1, "quantity": 2, "unit_price": 1000}, {"product_id": 2, "quantity": 1, "unit_price": 255}]


def test_members_pay_8_percent_less():
    assert amount_to_pay(LINES, member=True) == 2075


def test_the_cart_shows_the_same_amount():
    assert cart_summary(LINES, member=True) == {"subtotal": 2255, "discount": 180, "total": 2075}


def test_the_quote_shows_the_same_amount():
    assert quote_text(LINES, member=True) == "Your price: 2075 (with 8% member discount)"


# The tests below also need the change itself, so an untouched project earns nothing for them.
def test_other_customers_pay_the_full_price():
    assert amount_to_pay(LINES, member=True) == 2075
    assert amount_to_pay(LINES, member=False) == 2255
    assert cart_summary(LINES, member=False) == {"subtotal": 2255, "discount": 0, "total": 2255}
    assert quote_text(LINES, member=False) == "Your price: 2255"


def test_the_points_stay_the_same():
    assert amount_to_pay(LINES, member=True) == 2075
    assert points_earned(LINES) == 112
