import os
import subprocess
import sys
from pathlib import Path

import shop
from shop.db import open_db


def run(*args):
    env = {**os.environ, "PYTHONPATH": str(Path(shop.__file__).parents[1])}
    return subprocess.run([sys.executable, "-m", "shop.best_sellers", *map(str, args)], env=env, capture_output=True, text=True, timeout=60)


def make(path, products, orders):
    """products: (id, sku); orders: (status, [(product id, quantity, unit price)])"""
    db = open_db(str(path))
    db.execute("INSERT INTO customers (id, name, email) VALUES (1, 'Ada', 'ada@example.com')")
    db.executemany("INSERT INTO products (id, sku, name, price) VALUES (?, ?, 'x', 1)", products)
    for status, lines in orders:
        order_id = db.execute("INSERT INTO orders (customer_id, status, created_at) VALUES (1, ?, '2026-01-05T10:00:00+00:00')", (status,)).lastrowid
        db.executemany("INSERT INTO order_lines VALUES (?, ?, ?, ?)", [(order_id, *line) for line in lines])
    db.commit()
    db.close()
    return path


def test_prints_the_most_sold_first(tmp_path):
    path = make(tmp_path / "shop.db", [(1, "MUG"), (2, "PEN"), (3, "BAG")],
                [("paid", [(1, 2, 1000), (2, 9, 250)]), ("pending", [(1, 1, 905)])])
    res = run(path)
    assert res.returncode == 0
    assert res.stdout.splitlines() == ["PEN\t9\t22.50", "MUG\t3\t29.05"]


def test_top_and_its_default(tmp_path):
    path = make(tmp_path / "shop.db", [(n, f"S{n:02d}") for n in range(1, 13)], [("paid", [(n, n, 100) for n in range(1, 13)])])
    assert [r.split("\t")[0] for r in run(path, "--top", 3).stdout.splitlines()] == ["S12", "S11", "S10"]
    assert len(run(path).stdout.splitlines()) == 10


def test_leaves_out_cancelled_orders_and_sorts_equals_by_sku(tmp_path):
    path = make(tmp_path / "shop.db", [(1, "MUG"), (2, "BAG")],
                [("paid", [(1, 4, 100), (2, 4, 100)]), ("cancelled", [(1, 50, 100)])])
    assert run(path).stdout.splitlines() == ["BAG\t4\t4.00", "MUG\t4\t4.00"]


def test_a_missing_file_ends_with_code_1(tmp_path):
    assert run(make(tmp_path / "shop.db", [(1, "MUG")], [("paid", [(1, 1, 100)])])).returncode == 0
    res = run(tmp_path / "none.db")
    assert res.returncode == 1
    assert res.stdout == ""
    assert res.stderr.strip() and "Traceback" not in res.stderr
