from __future__ import annotations

from pathlib import Path

from fastapi import APIRouter
from fastapi.responses import FileResponse


router = APIRouter(include_in_schema=False)

_FRONTEND_DIR = Path(__file__).resolve().parents[2] / "frontend"
_INDEX_FILE = _FRONTEND_DIR / "index.html"


@router.get(
    "/",
    response_class=FileResponse,
    name="frontend.index",
)
def frontend_index() -> FileResponse:
    return FileResponse(
        _INDEX_FILE,
        media_type="text/html",
    )
