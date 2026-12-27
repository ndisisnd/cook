import csv
import io

HEADER = ["order_id", "date", "product", "quantity", "unit_price", "total"]


def add(db, order_id, customer_id, created_at, *lines):
    db.execute("INSERT INTO orders (id, customer_id, created_at) VALUES (?, ?, ?)", (order_id, customer_id, created_at))
    db.executemany("INSERT INTO order_lines VALUES (?, ?, ?, ?)", [(order_id, *line) for line in lines])
    db.commit()


def download(client, headers):
    res = client.get("/customers/me/orders.csv", headers=headers)
    assert res.status_code == 200
    assert res.headers["content-type"].startswith("text/csv")
    return list(csv.reader(io.StringIO(res.text.lstrip("\ufeff"), newline="")))


def test_one_row_per_product_oldest_order_first(client, db, ada):
    add(db, 1, 1, "2026-03-05T10:00:00+00:00", (2, 3, 250))
    add(db, 2, 1, "2026-02-01T10:00:00+00:00", (1, 1, 1000))
    assert download(client, ada) == [
        HEADER, ["2", "2026-02-01", "Mug", "1", "10.00", "10.00"], ["1", "2026-03-05", "Pen", "3", "2.50", "7.50"]]


def test_shows_the_price_that_was_paid(client, db, ada):
    add(db, 1, 1, "2026-03-05T10:00:00+00:00", (1, 2, 899), (2, 1, 5))
    rows = sorted(r[2:] for r in download(client, ada)[1:])
    assert rows == [["Mug", "2", "8.99", "17.98"], ["Pen", "1", "0.05", "0.05"]]


def test_gives_only_my_own_orders(client, db, ada):
    add(db, 1, 1, "2026-03-05T10:00:00+00:00", (1, 1, 1000))
    add(db, 2, 2, "2026-03-06T10:00:00+00:00", (1, 1, 1000))
    assert [r[0] for r in download(client, ada)[1:]] == ["1"]
    assert client.get("/customers/me/orders.csv").status_code == 401


def test_a_name_with_a_comma_stays_in_one_column(client, db, ada):
    db.execute("UPDATE products SET name = 'Mug, large' WHERE id = 1")
    add(db, 1, 1, "2026-03-05T10:00:00+00:00", (1, 1, 1000))
    assert download(client, ada)[1] == ["1", "2026-03-05", "Mug, large", "1", "10.00", "10.00"]
