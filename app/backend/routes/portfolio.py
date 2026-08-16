from __future__ import annotations

from typing import Annotated
from fastapi import APIRouter, Depends

from app.backend.authorization import CurrentIdentity, authenticated_user, investment_writer, get_current_identity
from app.backend.dependencies import BackendAPI, get_backend_api
from app.backend.schemas import PortfolioResponse, PortfolioFinancialHealthResponse, CashReserveSettingResponse, CashReserveSettingUpdateRequest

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
def portfolio_summary(
    identity: Annotated[CurrentIdentity, Depends(get_current_identity)],
    api: Annotated[BackendAPI, Depends(get_backend_api)],
) -> PortfolioResponse:
    return PortfolioResponse.model_validate(
        api.portfolio_summary(user_id=int(identity.user["id"]))
    )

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
    identity: Annotated[CurrentIdentity, Depends(get_current_identity)],
    api: Annotated[BackendAPI, Depends(get_backend_api)],
) -> PortfolioFinancialHealthResponse:
    return PortfolioFinancialHealthResponse.model_validate(
        api.portfolio_financial_health(user_id=int(identity.user["id"]))
    )


@router.get(
    "/portfolio/cash-reserve",
    response_model=CashReserveSettingResponse,
    summary="Pobierz zapas gotówki",
    description="Zwraca minimalny procent gotówki pozostawiany poza planem zakupów.",
    response_description="Aktualne ustawienie zapasu gotówki.",
    operation_id="portfolio.cash_reserve.get",
)
def cash_reserve_setting(
    identity: Annotated[CurrentIdentity, Depends(get_current_identity)],
    api: Annotated[BackendAPI, Depends(get_backend_api)],
) -> CashReserveSettingResponse:
    return CashReserveSettingResponse.model_validate(
        api.cash_reserve_setting(user_id=int(identity.user["id"]))
    )


@router.put(
    "/portfolio/cash-reserve",
    response_model=CashReserveSettingResponse,
    summary="Zmień zapas gotówki",
    description="Zapisuje minimalny procent gotówki używany przez plan zakupów i PurchaseService.",
    response_description="Zapisane ustawienie zapasu gotówki.",
    operation_id="portfolio.cash_reserve.update",
    dependencies=[Depends(investment_writer)],
)
def cash_reserve_setting_update(
    identity: Annotated[CurrentIdentity, Depends(get_current_identity)],
    request: CashReserveSettingUpdateRequest,
    api: Annotated[BackendAPI, Depends(get_backend_api)],
) -> CashReserveSettingResponse:
    try:
        return CashReserveSettingResponse.model_validate(
            api.cash_reserve_setting_update(
                min_cash_reserve_pct=request.min_cash_reserve_pct,
                user_id=int(identity.user["id"]),
            )
        )
    except ValueError as exc:
        from fastapi import HTTPException
        raise HTTPException(status_code=422, detail=str(exc)) from exc

@router.get(
    "/portfolio/performance",
    summary="Pobierz wyniki portfela",
    description=(
        "Zwraca bezpieczne metryki Performance dla aktualnie "
        "zalogowanego użytkownika. Globalna historia desktopowa nie jest "
        "używana jako prywatna historia Web."
    ),
    operation_id="portfolio.performance",
)
def portfolio_performance_endpoint(
    api: Annotated[BackendAPI, Depends(get_backend_api)],
    identity: Annotated[CurrentIdentity, Depends(get_current_identity)],
) -> dict:
    return api.portfolio_performance(user_id=int(identity.user["id"]))
