from __future__ import annotations

from typing import Annotated
from fastapi import APIRouter, Depends

from app.backend.authorization import authenticated_user
from app.backend.dependencies import BackendAPI, get_backend_api
from app.backend.schemas import PortfolioResponse, PortfolioFinancialHealthResponse

router = APIRouter(
    dependencies=[Depends(authenticated_user)],prefix="/api/v1", tags=["Portfolio"])

@router.get(
    "/portfolio",
    response_model=PortfolioResponse,
    summary="Pobierz podsumowanie portfela",
    description="Zwraca wartość portfela, niezrealizowany wynik i listę pozycji.",
    response_description="Aktualne podsumowanie portfela.",
    operation_id="portfolio.summary",
)
def portfolio_summary(api: Annotated[BackendAPI, Depends(get_backend_api)]) -> PortfolioResponse:
    return PortfolioResponse.model_validate(api.portfolio_summary())

@router.get(
    "/portfolio/financial-health",
    response_model=PortfolioFinancialHealthResponse,
    summary="Pobierz Financial Health portfela",
    description=(
        "Agreguje Financial Health wszystkich pozycji portfela, zwraca ranking, "
        "ważoną średnią, pokrycie danych, rozkład ratingów i najważniejsze flagi ryzyka."
    ),
    response_description="Financial Health całego portfela.",
    operation_id="portfolio.financial_health",
)
def portfolio_financial_health_endpoint(
    api: Annotated[BackendAPI, Depends(get_backend_api)],
) -> PortfolioFinancialHealthResponse:
    return PortfolioFinancialHealthResponse.model_validate(
        api.portfolio_financial_health()
    )
