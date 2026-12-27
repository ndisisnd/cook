import sqlite3

from fastapi import FastAPI

from shop import routes_customers, routes_orders, routes_products, routes_webhooks


def create_app(db: sqlite3.Connection, payment_secret: str = "dev-only") -> FastAPI:
    app = FastAPI()
    app.state.db = db
    app.state.payment_secret = payment_secret

    @app.get("/health")
    def health():
        return {"ok": True}

    app.include_router(routes_products.router)
    app.include_router(routes_orders.router)
    app.include_router(routes_customers.router)
    app.include_router(routes_webhooks.router)
    return app
