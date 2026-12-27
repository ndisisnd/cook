import sqlite3
from collections.abc import Callable
from datetime import UTC, datetime

from fastapi import FastAPI

from shop import routes_customers, routes_orders, routes_password_reset, routes_products
from shop.mail import SendMail, send_mail


def utc_now() -> datetime:
    return datetime.now(UTC)


def create_app(db: sqlite3.Connection, send_mail: SendMail = send_mail, now: Callable[[], datetime] = utc_now) -> FastAPI:
    app = FastAPI()
    app.state.db = db
    app.state.send_mail = send_mail
    app.state.now = now

    @app.get("/health")
    def health():
        return {"ok": True}

    app.include_router(routes_products.router)
    app.include_router(routes_orders.router)
    app.include_router(routes_customers.router)
    app.include_router(routes_password_reset.router)
    return app
