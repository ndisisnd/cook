import sqlite3
from pathlib import Path

from fastapi import FastAPI

from shop import routes_customers, routes_manuals, routes_orders, routes_products


def create_app(db: sqlite3.Connection, manuals: Path = Path("manuals")) -> FastAPI:
    app = FastAPI()
    app.state.db = db
    app.state.manuals = manuals

    @app.get("/health")
    def health():
        return {"ok": True}

    app.include_router(routes_products.router)
    app.include_router(routes_orders.router)
    app.include_router(routes_customers.router)
    app.include_router(routes_manuals.router)
    return app
