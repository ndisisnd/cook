from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from shop.deps import Db, User

router = APIRouter(prefix="/addresses")


class Address(BaseModel):
    street: str = Field(min_length=1)
    postcode: str = Field(min_length=1)
    city: str = Field(min_length=1)


@router.get("")
def list_addresses(db: Db, user: User):
    rows = db.execute("SELECT id, street, postcode, city FROM addresses WHERE customer_id = ? ORDER BY id", (user,))
    return [dict(r) for r in rows]


@router.post("", status_code=201)
def add(address: Address, db: Db, user: User):
    with db:
        new_id = db.execute(
            "INSERT INTO addresses (customer_id, street, postcode, city) VALUES (?, ?, ?, ?)",
            (user, address.street, address.postcode, address.city)).lastrowid
    return {"id": new_id, **address.model_dump()}


@router.put("/{address_id}")
def change(address_id: int, address: Address, db: Db, user: User):
    with db:
        found = db.execute(
            "UPDATE addresses SET street = ?, postcode = ?, city = ? WHERE id = ? AND customer_id = ?",
            (address.street, address.postcode, address.city, address_id, user)).rowcount
    if not found:
        raise HTTPException(404, "Address not found")
    return {"id": address_id, **address.model_dump()}


@router.delete("/{address_id}", status_code=204)
def remove(address_id: int, db: Db, user: User):
    with db:
        found = db.execute("DELETE FROM addresses WHERE id = ? AND customer_id = ?", (address_id, user)).rowcount
    if not found:
        raise HTTPException(404, "Address not found")
