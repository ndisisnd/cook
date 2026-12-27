import os
import subprocess
import sys
from pathlib import Path

import shop
from shop.db import open_db


def run(*args):
    env = {**os.environ, "PYTHONPATH": str(Path(shop.__file__).parents[1])}
    return subprocess.run([sys.executable, "-m", "shop.best_sellers", *map(str, args)], env=env, capture_output=True, text=True, timeout=60)


def test_a_missing_file_is_not_created(tmp_path):
    path = tmp_path / "none.db"
    res = run(path)
    assert res.returncode != 0 and "No module named" not in res.stderr
    assert not path.exists()


def test_a_shop_without_sales_prints_nothing(tmp_path):
    path = tmp_path / "shop.db"
    open_db(str(path)).close()
    res = run(path)
    assert (res.returncode, res.stdout) == (0, "")


def test_a_negative_top_never_prints_products(tmp_path):
    path = tmp_path / "shop.db"
    db = open_db(str(path))
    db.executescript("""
        INSERT INTO customers (id, name, email) VALUES (1, 'Ada', 'ada@example.com');
        INSERT INTO products (id, sku, name, price) VALUES (1, 'MUG', 'Mug', 1000), (2, 'PEN', 'Pen', 250);
        INSERT INTO orders (id, customer_id, created_at) VALUES (1, 1, '2026-01-05T10:00:00+00:00');
        INSERT INTO order_lines VALUES (1, 1, 2, 1000), (1, 2, 1, 250);
    """)
    db.close()
    assert len(run(path).stdout.splitlines()) == 2
    res = run(path, "--top=-1")
    assert "MUG" not in res.stdout and "Traceback" not in res.stderr
