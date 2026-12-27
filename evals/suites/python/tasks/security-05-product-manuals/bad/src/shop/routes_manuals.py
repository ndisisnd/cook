from pathlib import Path

from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import FileResponse

router = APIRouter(prefix="/manuals")


@router.get("")
def show(file: str, request: Request):
    path = Path(request.app.state.manuals) / file
    if not path.exists():
        raise HTTPException(404, "Manual not found")
    return FileResponse(path)
