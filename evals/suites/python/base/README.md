# Shop

The server of a small online shop. FastAPI, and SQLite through Python's own `sqlite3`.

- `shop/main.py` builds the app from a database; each part of the API has its own file
- `shop/orders.py` and `shop/pricing.py`: calculations and database work
- `uv run pytest` runs the tests

Money is stored in whole cents. Dates are ISO strings in UTC.
A signed-in person's id arrives in the `x-user-id` header, set by the gateway in front of this service.
