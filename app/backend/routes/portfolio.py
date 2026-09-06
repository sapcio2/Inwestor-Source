from __future__ import annotations

from typing import Annotated
from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field

from app.backend.authorization import CurrentIdentity, authenticated_user, investment_writer, get_current_identity
from app.backend.dependencies import BackendAPI, get_backend_api
from app.backend.schemas import PortfolioResponse, PortfolioFinancialHealthResponse, CashReserveSettingResponse, CashReserveSettingUpdateRequest

from app.services.portfolio_simulator import available_instruments, simulate as simulate_portfolio
from app.services.historical_prices import read_instrument_history, sync_instrument_history
from app.services.historical_scenario_engine import analyze_historical_scenario
from app.services.historical_scenario_interpreter import interpret_historical_scenario
from app.services.dividend_forecast import build_dividend_forecast
from app.services.dividend_history import build_dividend_market_history
from app.services.report_center import build_report_center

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
    "/portfolio/capital-plan",
    response_model=dict,
    summary="Pobierz plan kapitału",
    description=(
        "Zwraca prywatny, tylko-do-odczytu plan wykorzystania gotówki "
        "dla bieżącego użytkownika. Nie tworzy zleceń i nie zmienia decyzji."
    ),
    response_description="Analityczny plan kapitału bieżącego użytkownika.",
    operation_id="portfolio.capital_plan",
)
def portfolio_capital_plan(
    identity: Annotated[CurrentIdentity, Depends(get_current_identity)],
    api: Annotated[BackendAPI, Depends(get_backend_api)],
) -> dict:
    return api.portfolio_capital_plan(
        user_id=int(identity.user["id"]),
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

# Report Center 1 — upcoming reports for current user context.
@router.get(
    "/portfolio/reports/calendar", response_model=dict,
    summary="Pobierz kalendarz raportów",
    operation_id="portfolio.reports.calendar",
    description=(
        "Zwraca nadchodzące publikacje wyników z istniejącego kalendarza Inwestora "
        "oraz prywatny kontekst Portfela i Watchlisty bieżącego użytkownika."
    ),
)
def portfolio_reports_calendar(
    identity: Annotated[CurrentIdentity, Depends(get_current_identity)],
    api: Annotated[BackendAPI, Depends(get_backend_api)],
) -> dict:
    connection = getattr(api, "connection", None)
    if connection is None:
        from fastapi import HTTPException
        raise HTTPException(status_code=503, detail="Brak połączenia z bazą danych.")
    user_id = int(identity.user["id"])

    try:
        watchlist_items = api.watchlist_items(
            user_id=user_id,
            enabled_only=True,
        )
    except TypeError as exc:
        if "user_id" not in str(exc):
            raise
        watchlist_items = api.watchlist_items(
            enabled_only=True,
        )

    watchlist_tickers = {
        str(item.get("ticker") or "").strip().upper()
        for item in watchlist_items
        if bool(item.get("enabled", True))
        and str(item.get("ticker") or "").strip()
    }

    return build_report_center(
        connection,
        user_id=user_id,
        watchlist_tickers=watchlist_tickers,
    )


# Dividend Center 4 — source-labelled market dividend history.
@router.get(
    "/portfolio/dividends/history", response_model=dict,
    summary="Pobierz rynkową historię dywidend",
    operation_id="portfolio.dividends.history",
    description=(
        "Zwraca zapisaną lokalnie, oznaczoną źródłem historię dywidend na akcję. "
        "Dane rynkowe nie są mieszane z prywatnymi, rzeczywistymi wypłatami XTB."
    ),
)
def portfolio_dividend_history(
    identity: Annotated[CurrentIdentity, Depends(get_current_identity)],
    api: Annotated[BackendAPI, Depends(get_backend_api)],
) -> dict:
    connection = getattr(api, "connection", None)
    if connection is None:
        from fastapi import HTTPException
        raise HTTPException(status_code=503, detail="Brak połączenia z bazą danych.")
    return build_dividend_market_history(connection)


# Dividend Center 3 — current-user dividend forecast.
@router.get(
    "/portfolio/dividends/forecast", response_model=dict,
    summary="Pobierz prognozę dywidend portfela",
    operation_id="portfolio.dividends.forecast",
    description="Zwraca kalendarz przyszłych dywidend GPW z kontekstem pozycji bieżącego użytkownika.",
)
def portfolio_dividend_forecast(
    identity: Annotated[CurrentIdentity, Depends(get_current_identity)],
    api: Annotated[BackendAPI, Depends(get_backend_api)],
) -> dict:
    connection = getattr(api, "connection", None)
    if connection is None:
        from fastapi import HTTPException
        raise HTTPException(status_code=503, detail="Brak połączenia z bazą danych.")
    return build_dividend_forecast(connection, user_id=int(identity.user["id"]))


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


def _portfolio_simulator_cash_reserve_pct(api: BackendAPI, *, user_id: int) -> float:
    # Read private cash reserve when supported; keep legacy API compatibility.
    getter = getattr(api, "cash_reserve_setting", None)
    if not callable(getter):
        return 0.0

    setting = getter(user_id=user_id) or {}
    try:
        value = float(setting.get("min_cash_reserve_pct") or 0.0)
    except (TypeError, ValueError, AttributeError):
        value = 0.0
    return max(0.0, min(90.0, value))

# RC1.17.0c — Historical Price Data Foundation.
@router.get(
    "/portfolio/history/{ticker}",
    summary="Pobierz dzienną historię ceny instrumentu",
    description=(
        "Zwraca zapisaną lokalnie historię cen instrumentu dla bieżącego użytkownika i wskazanego rynku."
    ),
)
def portfolio_instrument_history(
    ticker: str,
    api: Annotated[BackendAPI, Depends(get_backend_api)],
    market: str = "",
    limit: int = 3000,
) -> dict:
    connection = getattr(api, "connection", None)
    if connection is None:
        from fastapi import HTTPException
        raise HTTPException(status_code=503, detail="Brak połączenia z bazą danych.")
    return read_instrument_history(
        connection, ticker=ticker, market=market, limit=limit
    )


@router.post(
    "/portfolio/history/{ticker}/sync",
    summary="Uzupełnij historię ceny instrumentu",
    description=(
        "Synchronizuje lokalną historię cen instrumentu z dostawcą danych rynkowych i zwraca wynik synchronizacji."
    ),
)
def portfolio_instrument_history_sync(
    ticker: str,
    api: Annotated[BackendAPI, Depends(get_backend_api)],
    market: str = "",
    period: str = "5y",
) -> dict:
    connection = getattr(api, "connection", None)
    if connection is None:
        from fastapi import HTTPException
        raise HTTPException(status_code=503, detail="Brak połączenia z bazą danych.")
    try:
        return sync_instrument_history(
            connection, ticker=ticker, market=market, period=period
        )
    except ValueError as exc:
        from fastapi import HTTPException
        raise HTTPException(status_code=422, detail=str(exc)) from exc


# RC1.17.0d — Historical Scenario Simulator Foundation.
@router.get(
    "/portfolio/simulator/scenario-analysis/{ticker}",
    summary="Analizuj historyczny scenariusz instrumentu",
    description=(
        "Analizuje lokalną historię ceny instrumentu w nakładających się "
        "oknach kalendarzowych. Wynik jest statystyką historyczną, a nie "
        "prognozą przyszłej ceny."
    ),
    operation_id="portfolio.simulator.scenario_analysis",
)
def portfolio_simulator_scenario_analysis(
    ticker: str,
    api: Annotated[BackendAPI, Depends(get_backend_api)],
    market: str = "",
    horizon_months: int = 12,
    quantity: float = 1.0,
) -> dict:
    connection = getattr(api, "connection", None)
    if connection is None:
        from fastapi import HTTPException
        raise HTTPException(status_code=503, detail="Brak połączenia z bazą danych.")
    try:
        result = analyze_historical_scenario(
            connection,
            ticker=ticker,
            market=market,
            horizon_months=horizon_months,
            quantity=quantity,
        )
        result = dict(result)
        result["interpretation"] = interpret_historical_scenario(result)
        return result
    except ValueError as exc:
        from fastapi import HTTPException
        raise HTTPException(status_code=422, detail=str(exc)) from exc

# RC1.17.0a — Web Portfolio Simulator Foundation.
class PortfolioSimulatorActionRequest(BaseModel):
    ticker: str = Field(min_length=1, max_length=32)
    side: str = Field(pattern="^(BUY|SELL)$")
    quantity: float = Field(gt=0)
    price: float = Field(default=0.0, ge=0)


class PortfolioSimulatorRunRequest(BaseModel):
    actions: list[PortfolioSimulatorActionRequest] = Field(default_factory=list)
    starting_cash_pln: float | None = Field(default=None, ge=0)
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
    identity: Annotated[CurrentIdentity, Depends(get_current_identity)],
) -> dict:
    connection = getattr(api, "connection", None)
    if connection is None:
        from fastapi import HTTPException
        raise HTTPException(status_code=503, detail="Brak połączenia z bazą danych.")

    user_id = int(identity.user["id"])
    portfolio = api.portfolio_summary(user_id=user_id)
    summary = portfolio.get("summary") or {}
    positions = portfolio.get("positions") or []

    ordered = sorted(
        positions,
        key=lambda item: float(item.get("value_pln") or 0.0),
        reverse=True,
    )
    top3_pct = sum(
        float(item.get("position_weight_pct") or 0.0)
        for item in ordered[:3]
    )
    largest = ordered[0] if ordered else {}

    reserve_pct = _portfolio_simulator_cash_reserve_pct(
        api,
        user_id=user_id,
    )

    return {
        "items": available_instruments(connection),
        "context": {
            "available_cash_pln": float(summary.get("available_cash_pln") or 0.0),
            "positions_value_pln": float(summary.get("value_pln") or 0.0),
            "net_worth_pln": float(summary.get("net_worth_pln") or 0.0),
            "position_count": int(summary.get("position_count") or 0),
            "top3_pct": top3_pct,
            "largest_position_ticker": str(largest.get("ticker") or ""),
            "largest_position_pct": float(
                largest.get("position_weight_pct") or 0.0
            ),
            "min_cash_reserve_pct": reserve_pct,
        },
    }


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

    user_id = int(identity.user["id"])
    starting_cash_pln = request.starting_cash_pln
    if starting_cash_pln is None:
        portfolio = api.portfolio_summary(user_id=user_id)
        starting_cash_pln = float(
            (portfolio.get("summary") or {}).get("available_cash_pln") or 0.0
        )

    result = simulate_portfolio(
        connection,
        [item.model_dump() for item in request.actions],
        starting_cash_pln=float(starting_cash_pln),
        max_position_pct=float(request.max_position_pct),
        user_id=user_id,
    )

    reserve_pct = _portfolio_simulator_cash_reserve_pct(
        api,
        user_id=user_id,
    )

    comparison = result.get("comparison") or {}
    before = comparison.get("before") or {}
    initial_total = float(
        before.get("total_pln")
        or (
            float(result.get("initial_positions_value_pln") or 0.0)
            + float(starting_cash_pln)
        )
    )
    required_reserve = round(initial_total * reserve_pct / 100.0, 2)

    action_rows = result.get("actions") or []
    buy_total = round(
        sum(
            float(item.get("amount_pln") or 0.0)
            for item in action_rows
            if str(item.get("side") or "").upper() == "BUY"
        ),
        2,
    )
    sell_total = round(
        sum(
            float(item.get("amount_pln") or 0.0)
            for item in action_rows
            if str(item.get("side") or "").upper() == "SELL"
        ),
        2,
    )

    cash_after = round(float(result.get("cash_after_pln") or 0.0), 2)
    safe_buy_budget = round(
        max(0.0, float(starting_cash_pln) + sell_total - required_reserve),
        2,
    )
    reserve_shortfall = round(max(0.0, required_reserve - cash_after), 2)
    negative_cash_shortfall = round(max(0.0, -cash_after), 2)

    if cash_after < 0:
        status = "NEGATIVE_CASH"
    elif reserve_shortfall > 0:
        status = "RESERVE_BREACH"
    else:
        status = "OK"

    single_buy = [
        item
        for item in action_rows
        if str(item.get("side") or "").upper() == "BUY"
    ]
    single_sell = [
        item
        for item in action_rows
        if str(item.get("side") or "").upper() == "SELL"
    ]
    suggested_max_quantity = None
    suggested_ticker = ""
    if len(single_buy) == 1 and not single_sell:
        item = single_buy[0]
        quantity = float(item.get("quantity") or 0.0)
        amount = float(item.get("amount_pln") or 0.0)
        if quantity > 0 and amount > 0:
            unit_cost = amount / quantity
            suggested_max_quantity = int(safe_buy_budget // unit_cost)
            suggested_ticker = str(item.get("ticker") or "")

    result["feasibility"] = {
        "status": status,
        "reserve_pct": reserve_pct,
        "starting_cash_pln": round(float(starting_cash_pln), 2),
        "required_reserve_pln": required_reserve,
        "safe_buy_budget_pln": safe_buy_budget,
        "buy_total_pln": buy_total,
        "sell_total_pln": sell_total,
        "cash_after_pln": cash_after,
        "reserve_shortfall_pln": reserve_shortfall,
        "negative_cash_shortfall_pln": negative_cash_shortfall,
        "suggested_ticker": suggested_ticker,
        "suggested_max_quantity": suggested_max_quantity,
    }
    return result
