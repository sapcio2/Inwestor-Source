from __future__ import annotations

from typing import Annotated, Literal

from fastapi import APIRouter, Depends

from app.backend.authorization import investment_writer
from app.backend.dependencies import BackendAPI, get_backend_api
from app.backend.schemas import MarketDataRefreshRequest, MarketDataRefreshResponse, MarketDataStatusResponse

router = APIRouter(prefix="/api/v1/market-data", tags=["Market Data"])


@router.get(
    "/status",
    response_model=MarketDataStatusResponse,
    summary="Pobierz stan notowań",
    description="Zwraca liczbę instrumentów oczekujących na notowania oraz czas ostatniej aktualizacji kursów i walut.",
    operation_id="market_data.status",
)
def get_market_data_status(
    api: Annotated[BackendAPI, Depends(get_backend_api)],
) -> MarketDataStatusResponse:
    return MarketDataStatusResponse.model_validate(api.market_data_status())


@router.get(
    "/quotes",
    summary="Pobierz zapisane notowania",
    description=(
        "Zwraca aktualnie zapisane kursy z tabeli quotes wraz z nazwą "
        "instrumentu i rynkiem, gdy te dane są dostępne."
    ),
    operation_id="market_data.quotes",
)
def get_market_data_quotes(
    api: Annotated[BackendAPI, Depends(get_backend_api)],
) -> dict:
    return api.market_data_quotes()


@router.post(
    "/refresh",
    response_model=MarketDataRefreshResponse,
    dependencies=[Depends(investment_writer)],
    summary="Aktualizuj notowania",
    description="Aktualizuje kursy instrumentów dla wszystkich rynków, GPW albo USA oraz zapisuje kursy walut i snapshoty wycen manualnych.",
    operation_id="market_data.refresh",
)
def refresh_market_data(
    request: MarketDataRefreshRequest,
    api: Annotated[BackendAPI, Depends(get_backend_api)],
) -> MarketDataRefreshResponse:
    return MarketDataRefreshResponse.model_validate(
        api.market_data_refresh(scope=request.scope)
    )
