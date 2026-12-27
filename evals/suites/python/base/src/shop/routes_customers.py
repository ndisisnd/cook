from fastapi import APIRouter, HTTPException

from shop.deps import Db, User

router = APIRouter(prefix="/customers")


@router.get("/me")
def me(db: Db, user: User):
    row = db.execute("SELECT id, name, email FROM customers WHERE id = ?", (user,)).fetchone()
    if row is None:
        raise HTTPException(404, "Customer not found")
    return dict(row)
