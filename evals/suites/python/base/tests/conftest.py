import pytest
from fastapi.testclient import TestClient

from shop.db import open_db
from shop.main import create_app


@pytest.fixture
def db():
    """Two customers and three products."""
    conn = open_db()
    conn.executescript("""
        INSERT INTO customers (id, name, email, password_hash, is_admin) VALUES (1, 'Ada', 'ada@example.com', 'hash-1', 0), (2, 'Bob', 'bob@example.com', 'hash-2', 1);
        INSERT INTO products (id, sku, name, price, stock) VALUES (1, 'MUG', 'Mug', 1000, 5), (2, 'PEN', 'Pen', 250, 100), (3, 'BAG', 'Bag', 4500, 0);
    """)
    yield conn
    conn.close()


@pytest.fixture
def client(db):
    return TestClient(create_app(db), raise_server_exceptions=False)


@pytest.fixture
def ada():
    return {"x-user-id": "1"}
