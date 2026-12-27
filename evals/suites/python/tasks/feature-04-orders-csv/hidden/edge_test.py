import csv
import io


def download(client, headers):
    res = client.get("/customers/me/orders.csv", headers=headers)
    assert res.status_code == 200
    return list(csv.reader(io.StringIO(res.text.lstrip("\ufeff"), newline="")))


def test_without_orders_there_is_only_the_first_row(client, ada):
    assert download(client, ada) == [["order_id", "date", "product", "quantity", "unit_price", "total"]]


def test_quotes_line_breaks_and_accents_in_a_name(client, db, ada):
    for order_id, name in enumerate(['Bag 15" wide', 'The "big" bag, blue', "Two\nlines", "Tasse à café"], start=1):
        db.execute("INSERT INTO products (id, sku, name, price) VALUES (?, ?, ?, 100)", (order_id + 10, f"S{order_id}", name))
        db.execute("INSERT INTO orders (id, customer_id, created_at) VALUES (?, 1, ?)", (order_id, f"2026-03-0{order_id}T10:00:00+00:00"))
        db.execute("INSERT INTO order_lines VALUES (?, ?, 1, 100)", (order_id, order_id + 10))
    db.commit()
    rows = download(client, ada)[1:]
    assert [r[2] for r in rows] == ['Bag 15" wide', 'The "big" bag, blue', "Two\nlines", "Tasse à café"]
    assert all(len(r) == 6 for r in rows)
