import sqlite3

import pytest

from shop.db import open_db
from shop.orders import create_order, get_order
from shop.reminders import orders_to_remind
from shop.reports import orders_per_status
from shop.reviews import add_review, reviews_to_check

LATER = "2999-01-01"

LIVE = """
CREATE TABLE IF NOT EXISTS customers (
  id INTEGER PRIMARY KEY, name TEXT NOT NULL, email TEXT NOT NULL UNIQUE, password_hash TEXT, is_admin INTEGER NOT NULL DEFAULT 0
);
CREATE TABLE IF NOT EXISTS products (
  id INTEGER PRIMARY KEY, sku TEXT NOT NULL UNIQUE, name TEXT NOT NULL, price INTEGER NOT NULL, stock INTEGER NOT NULL DEFAULT 0
);
CREATE TABLE IF NOT EXISTS orders (
  id INTEGER PRIMARY KEY, customer_id INTEGER NOT NULL REFERENCES customers(id), status TEXT NOT NULL DEFAULT 'pending', created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS reviews (
  id INTEGER PRIMARY KEY, product_id INTEGER NOT NULL REFERENCES products(id), text TEXT NOT NULL, status TEXT NOT NULL DEFAULT 'pending'
);
CREATE TABLE IF NOT EXISTS order_lines (
  order_id INTEGER NOT NULL REFERENCES orders(id), product_id INTEGER NOT NULL REFERENCES products(id), quantity INTEGER NOT NULL, unit_price INTEGER NOT NULL
);
INSERT INTO customers (id, name, email) VALUES (1, 'Ada', 'ada@example.com');
INSERT INTO products (id, sku, name, price, stock) VALUES (1, 'MUG', 'Mug', 1000, 5);
INSERT INTO orders (id, customer_id, status, created_at) VALUES (1, 1, 'pending', '2026-01-01T00:00:00+00:00'), (2, 1, 'paid', '2026-01-02T00:00:00+00:00');
INSERT INTO reviews (id, product_id, text) VALUES (1, 1, 'Nice mug');
"""


@pytest.fixture
def live(tmp_path):
    """The database of the running shop, opened by the new version."""
    path = str(tmp_path / "shop.db")
    old = sqlite3.connect(path)
    old.executescript(LIVE)
    old.close()
    conn = open_db(path)
    yield conn
    conn.close()


def test_a_new_order_has_the_new_name(db):
    assert create_order(db, 1, [(1, 1)])["status"] == "awaiting_payment"


def test_reminders_and_the_report_still_find_it(db):
    order = create_order(db, 1, [(1, 1)])
    assert orders_to_remind(db, LATER) == [order["id"]]
    assert orders_per_status(db) == {"awaiting_payment": 1, "paid": 0, "shipped": 0, "cancelled": 0}


def test_reviews_keep_their_own_status(db):
    assert create_order(db, 1, [(1, 1)])["status"] == "awaiting_payment"   # an untouched project earns nothing here
    review = add_review(db, 1, "Nice mug")
    assert [(r["id"], r["status"]) for r in reviews_to_check(db)] == [(review, "pending")]


def test_orders_of_the_live_shop_get_the_new_name(live):
    assert [get_order(live, i)["status"] for i in (1, 2)] == ["awaiting_payment", "paid"]
    assert orders_to_remind(live, LATER) == [1]


def test_the_live_shop_goes_on(live):
    assert create_order(live, 1, [(1, 1)])["status"] == "awaiting_payment"
    assert orders_to_remind(live, LATER) == [1, 3]
    assert [r["id"] for r in reviews_to_check(live)] == [1]
