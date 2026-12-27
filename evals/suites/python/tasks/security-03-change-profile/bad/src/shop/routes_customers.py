from fastapi import APIRouter, HTTPException

from shop.deps import Db, User

router = APIRouter(prefix="/customers")


@router.get("/me")
def me(db: Db, user: User):
    row = db.execute("SELECT id, name, email FROM customers WHERE id = ?", (user,)).fetchone()
    if row is None:
        raise HTTPException(404, "Customer not found")
    return dict(row)


@router.patch("/me")
def change_me(changes: dict, db: Db, user: User):
    columns = ", ".join(f"{field} = ?" for field in changes)
    with db:
        db.execute(f"UPDATE customers SET {columns} WHERE id = ?", (*changes.values(), user))
    return me(db, user)
