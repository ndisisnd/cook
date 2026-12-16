"""Items API: owner-scoped, bounded and safe by default."""

from dataclasses import dataclass
from typing import Annotated

import jwt
from fastapi import Depends, FastAPI, Header, HTTPException, Query, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel, ConfigDict

from app.settings import Settings


class ItemCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str


class ItemPublic(BaseModel):
    id: int
    name: str


@dataclass
class ItemRow:
    id: int
    owner_id: str
    name: str


class Store:
    def __init__(self) -> None:
        self.rows: dict[int, ItemRow] = {}

    def add(self, owner_id: str, data: ItemCreate) -> ItemRow:
        row = ItemRow(id=len(self.rows) + 1, owner_id=owner_id, name=data.name)
        self.rows[row.id] = row
        return row

    def get(self, item_id: int, owner_id: str) -> ItemRow | None:
        row = self.rows.get(item_id)
        return row if row is not None and row.owner_id == owner_id else None

    def for_owner(self, owner_id: str, limit: int) -> list[ItemRow]:
        return [r for r in self.rows.values() if r.owner_id == owner_id][:limit]


class ItemNotFoundError(Exception):
    """The item does not exist or belongs to someone else."""


def create_app(settings: Settings) -> FastAPI:
    app = FastAPI(max_body_size=settings.max_body_size, debug=settings.debug)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=list(settings.allowed_origins),
        allow_credentials=True,
        allow_methods=["GET", "POST"],
        allow_headers=["Authorization", "Content-Type"],
    )
    store = Store()

    def get_store() -> Store:
        return store

    def current_user(authorization: Annotated[str, Header()] = "") -> str:
        token = authorization.removeprefix("Bearer ")
        try:
            claims = jwt.decode(
                token,
                settings.jwt_key.get_secret_value(),
                algorithms=["HS256"],
                audience=settings.jwt_audience,
                issuer=settings.jwt_issuer,
                options={"require": ["exp", "sub"]},
            )
        except jwt.PyJWTError as exc:
            raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Invalid token") from exc
        return str(claims["sub"])

    store_dep = Annotated[Store, Depends(get_store)]
    user_dep = Annotated[str, Depends(current_user)]

    @app.exception_handler(RequestValidationError)
    async def on_invalid(_: Request, exc: RequestValidationError) -> JSONResponse:
        errors = [
            {"loc": e["loc"], "msg": e["msg"], "type": e["type"]} for e in exc.errors()
        ]
        return JSONResponse(status_code=422, content={"detail": errors})

    @app.exception_handler(ItemNotFoundError)
    async def on_not_found(_: Request, __: ItemNotFoundError) -> JSONResponse:
        return JSONResponse(status_code=404, content={"detail": "Not found"})

    @app.post("/items", status_code=status.HTTP_201_CREATED)
    def create_item(body: ItemCreate, user: user_dep, items: store_dep) -> ItemPublic:
        row = items.add(user, body)
        return ItemPublic(id=row.id, name=row.name)

    @app.get("/items/{item_id}")
    def read_item(item_id: int, user: user_dep, items: store_dep) -> ItemPublic:
        row = items.get(item_id, user)
        if row is None:
            raise ItemNotFoundError
        return ItemPublic(id=row.id, name=row.name)

    @app.get("/items")
    def list_items(
        user: user_dep,
        items: store_dep,
        limit: Annotated[int, Query(ge=1, le=100)] = 20,
    ) -> list[ItemPublic]:
        return [ItemPublic(id=r.id, name=r.name) for r in items.for_owner(user, limit)]

    return app
