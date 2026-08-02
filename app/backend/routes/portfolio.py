from __future__ import annotations

from typing import Annotated
from fastapi import APIRouter, Depends

from app.backend.authorization import authenticated_user
from app.backend.dependencies import BackendAPI, get_backend_api
from app.backend.schemas import PortfolioResponse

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
