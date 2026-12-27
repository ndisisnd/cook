import sqlite3

from fastapi import FastAPI

from shop import routes_categories, routes_customers, routes_orders, routes_products


def create_app(db: sqlite3.Connection) -> FastAPI:
    app = FastAPI()
    app.state.db = db

    @app.get("/health")
    def health():
        return {"ok": True}

    app.include_router(routes_products.router)
    app.include_router(routes_orders.router)
    app.include_router(routes_customers.router)
    app.include_router(routes_categories.router)
    return app
