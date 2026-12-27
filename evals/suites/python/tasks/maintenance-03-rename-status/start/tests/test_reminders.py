from shop.orders import create_order
from shop.reminders import orders_to_remind


def test_reminds_only_of_older_orders(db):
    order = create_order(db, 1, [(1, 1)])
    assert orders_to_remind(db, "2999-01-01") == [order["id"]]
    assert orders_to_remind(db, "2000-01-01") == []
