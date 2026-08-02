from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends

from app.backend.dependencies import (
    BackendAPI,
    get_backend_api,
)
from app.backend.schemas import (
    HealthResponse,
)


router = APIRouter(
    tags=["system"],
)


@router.get(
    "/health",
    response_model=HealthResponse,
    summary="Stan backendu",
)
def health(
    api: Annotated[
        BackendAPI,
        Depends(get_backend_api),
    ],
) -> HealthResponse:
    report = api.health()

    return HealthResponse(
        status="ok",
        service="inwestor-backend",
        version="5.0 RC0.1",
        database=str(
            report.get(
                "database",
                "UNKNOWN",
            )
        ),
        schema_version=int(
            report.get(
                "schema_version",
                0,
            )
        ),
        plugins=int(
            report.get(
                "plugins",
                0,
            )
        ),
    )
