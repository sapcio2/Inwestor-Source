from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends

from app.backend.dependencies import (
    BackendAPI,
    get_backend_api,
)
from app.backend.schemas import (
    PortfolioSummaryResponse,
)


router = APIRouter(
    prefix="/api/v1",
    tags=["portfolio"],
)


@router.get(
    "/portfolio",
    response_model=PortfolioSummaryResponse,
    summary="Podsumowanie portfela",
)
def portfolio_summary(
    api: Annotated[
        BackendAPI,
        Depends(get_backend_api),
    ],
) -> PortfolioSummaryResponse:
    report = api.portfolio_summary()

    return PortfolioSummaryResponse(
        position_count=int(
            report.get("position_count", 0)
        ),
        value_pln=float(
            report.get("value_pln", 0.0)
        ),
        gain_pln=float(
            report.get("gain_pln", 0.0)
        ),
        positions=list(
            report.get("positions", [])
        ),
    )
