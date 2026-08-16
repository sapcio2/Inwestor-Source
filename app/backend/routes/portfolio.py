from __future__ import annotations

from typing import Annotated
from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field

from app.backend.authorization import CurrentIdentity, authenticated_user, investment_writer, get_current_identity
from app.backend.dependencies import BackendAPI, get_backend_api
from app.backend.schemas import PortfolioResponse, PortfolioFinancialHealthResponse, CashReserveSettingResponse, CashReserveSettingUpdateRequest

from app.services.portfolio_simulator import available_instruments, simulate as simulate_portfolio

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


# RC1.17.0a — Web Portfolio Simulator Foundation.
class PortfolioSimulatorActionRequest(BaseModel):
    ticker: str = Field(min_length=1, max_length=32)
    side: str = Field(pattern="^(BUY|SELL)$")
    quantity: float = Field(gt=0)
    price: float = Field(default=0.0, ge=0)


class PortfolioSimulatorRunRequest(BaseModel):
    actions: list[PortfolioSimulatorActionRequest] = Field(default_factory=list)
    starting_cash_pln: float = Field(default=10000.0, ge=0)
    max_position_pct: float = Field(default=12.0, gt=0, le=100)


@router.get(
    "/portfolio/simulator/instruments",
    summary="Pobierz instrumenty do symulatora portfela",
    description=(
        "Zwraca katalog instrumentów dostępnych dla nieinwazyjnej symulacji portfela."
    ),
    operation_id="portfolio.simulator.instruments",
)
def portfolio_simulator_instruments(
    api: Annotated[BackendAPI, Depends(get_backend_api)],
) -> dict:
    connection = getattr(api, "connection", None)
    if connection is None:
        from fastapi import HTTPException
        raise HTTPException(status_code=503, detail="Brak połączenia z bazą danych.")
    return {"items": available_instruments(connection)}


@router.post(
    "/portfolio/simulator/run",
    summary="Uruchom symulację portfela",
    description=(
        "Uruchamia nieinwazyjną symulację BUY/SELL na prywatnym portfelu "
        "aktualnie zalogowanego użytkownika. Nie zapisuje zleceń ani transakcji."
    ),
    operation_id="portfolio.simulator.run",
)
def portfolio_simulator_run(
    request: PortfolioSimulatorRunRequest,
    api: Annotated[BackendAPI, Depends(get_backend_api)],
    identity: Annotated[CurrentIdentity, Depends(get_current_identity)],
) -> dict:
    connection = getattr(api, "connection", None)
    if connection is None:
        from fastapi import HTTPException
        raise HTTPException(status_code=503, detail="Brak połączenia z bazą danych.")

    return simulate_portfolio(
        connection,
        [item.model_dump() for item in request.actions],
        starting_cash_pln=float(request.starting_cash_pln),
        max_position_pct=float(request.max_position_pct),
        user_id=int(identity.user["id"]),
    )
