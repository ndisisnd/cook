from shop.cart import cart_summary
from shop.checkout import amount_to_pay
from shop.points import points_earned
from shop.quotes import quote_text

LINES = [{"product_id": 1, "quantity": 3, "unit_price": 333}]


def test_the_full_price():
    assert amount_to_pay(LINES, member=False) == 999
    assert cart_summary(LINES, member=False) == {"subtotal": 999, "discount": 0, "total": 999}
    assert quote_text(LINES, member=False) == "Your price: 999"


def test_members_pay_less():
    assert amount_to_pay(LINES, member=True) < 999


def test_points():
    assert points_earned(LINES) == 49
