from __future__ import annotations

from typing import Annotated
from fastapi import APIRouter, Depends

from app.backend.dependencies import BackendAPI, get_backend_api
from app.backend.openapi_metadata import API_VERSION
from app.backend.schemas import HealthResponse

router = APIRouter(tags=["System"])

def _response(api: BackendAPI) -> HealthResponse:
    report = api.health()
    return HealthResponse(
        status="ok",
        service="inwestor-backend",
        version=API_VERSION,
        database=str(report.get("database", "UNKNOWN")),
        schema_version=int(report.get("schema_version", 0)),
        plugins=int(report.get("plugins", 0)),
    )

@router.get(
    "/api/v1/health",
    response_model=HealthResponse,
    summary="Sprawdź stan backendu",
    description="Sprawdza bazę SQLite, wersję schematu i rejestr pluginów.",
    response_description="Bieżący stan backendu.",
    operation_id="system.health",
)
def api_health(api: Annotated[BackendAPI, Depends(get_backend_api)]) -> HealthResponse:
    return _response(api)

@router.get(
    "/health",
    response_model=HealthResponse,
    include_in_schema=False,
    operation_id="system.health_legacy",
)
def health(api: Annotated[BackendAPI, Depends(get_backend_api)]) -> HealthResponse:
    return _response(api)
