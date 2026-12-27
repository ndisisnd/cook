from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import FileResponse

router = APIRouter(prefix="/manuals")


@router.get("")
def show(file: str, request: Request):
    folder = request.app.state.manuals.resolve()
    path = (folder / file).resolve()
    if not path.is_relative_to(folder) or not path.is_file():
        raise HTTPException(404, "Manual not found")
    return FileResponse(path)
