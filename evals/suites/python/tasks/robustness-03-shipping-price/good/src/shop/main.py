import sqlite3

from fastapi import FastAPI

from shop import routes_customers, routes_orders, routes_products, routes_shipping
from shop.carrier import Carrier, HttpCarrier


def create_app(db: sqlite3.Connection, carrier: Carrier | None = None) -> FastAPI:
    app = FastAPI()
    app.state.db = db
    app.state.carrier = carrier or HttpCarrier()

    @app.get("/health")
    def health():
        return {"ok": True}

    app.include_router(routes_products.router)
    app.include_router(routes_orders.router)
    app.include_router(routes_customers.router)
    app.include_router(routes_shipping.router)
    return app
