from __future__ import annotations

import re

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status

from app.backend.authorization import CurrentIdentity, get_current_identity
from app.backend.dependencies import BackendAPI, get_backend_api
from app.backend.openapi_metadata import API_VERSION
from app.backend.schemas import (
    HomeAssistantHealthResponse,
    HomeAssistantFreshnessResponse,
    HomeAssistantFreshnessSource,
    HomeAssistantPortfolioResponse,
    HomeAssistantPositionItem,
    HomeAssistantPositionsResponse,
    HomeAssistantBuySignalItem,
    HomeAssistantBuySignalsResponse,
    HomeAssistantWatchlistItem,
    HomeAssistantWatchlistResponse,
    HomeAssistantSensorItem,
    HomeAssistantSensorsResponse,
    HomeAssistantStatusResponse,
)
from app.core.services.identity import UserRole
from app.services.report_center import build_report_center
from app.services.dividend_forecast import build_dividend_forecast


router = APIRouter(
    prefix="/api/v1/home-assistant",
    tags=["Home Assistant"],
)


def home_assistant_reader(
    identity: Annotated[CurrentIdentity, Depends(get_current_identity)],
) -> CurrentIdentity:
    """Require a READONLY identity authenticated by a long-lived API token."""
    if not bool(identity.session.get("api_token", False)):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Home Assistant API wymaga uwierzytelnienia Bearer API token.",
        )

    if identity.role != UserRole.READONLY.value:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Home Assistant API wymaga dedykowanego użytkownika READONLY.",
        )

    return identity


@router.get(
    "/status",
    response_model=HomeAssistantStatusResponse,
    summary="Sprawdź gotowość integracji Home Assistant",
    description=(
        "Bezpieczny endpoint diagnostyczny HA5a. Jest dostępny wyłącznie przez "
        "Bearer API token użytkownika READONLY i nie zwraca danych portfela, "
        "watchlisty, transakcji ani innych prywatnych danych inwestycyjnych."
    ),
    response_description="Stan read-only integracji Home Assistant.",
    operation_id="home_assistant.status",
)
def home_assistant_status(
    identity: Annotated[CurrentIdentity, Depends(home_assistant_reader)],
) -> HomeAssistantStatusResponse:
    return HomeAssistantStatusResponse(
        status="ok",
        service="inwestor-home-assistant",
        foundation="HA5a",
        read_only=True,
        private_data_exposed=False,
        authentication="bearer_api_token",
        user_id=int(identity.user["id"]),
        username=str(identity.user["username"]),
        role="READONLY",
        capabilities=["status"],
    )


@router.get(
    "/portfolio",
    response_model=HomeAssistantPortfolioResponse,
    summary="Pobierz agregowane metryki portfela dla Home Assistant",
    description=(
        "HA5b zwraca wyłącznie agregowane metryki portfela użytkownika źródłowego "
        "jawnie przypisanego do konta Home Assistant. Nie zwraca pozycji, tickerów, "
        "rachunków, transakcji ani innych rekordów szczegółowych."
    ),
    response_description="Agregowane, read-only metryki portfela.",
    operation_id="home_assistant.portfolio",
)
def home_assistant_portfolio(
    identity: Annotated[CurrentIdentity, Depends(home_assistant_reader)],
    api: Annotated[BackendAPI, Depends(get_backend_api)],
) -> HomeAssistantPortfolioResponse:
    reader_user_id = int(identity.user["id"])
    source_user_id = api.home_assistant_source_user_id(reader_user_id)
    if source_user_id is None:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Brak aktywnego grantu danych dla Home Assistant.",
        )

    portfolio = api.portfolio_summary(user_id=int(source_user_id))
    summary = dict(portfolio.get("summary") or {})
    return HomeAssistantPortfolioResponse(
        status="ok",
        service="inwestor-home-assistant",
        foundation="HA5b",
        read_only=True,
        reader_user_id=reader_user_id,
        source_user_id=int(source_user_id),
        summary=summary,
    )



@router.get(
    "/positions",
    response_model=HomeAssistantPositionsResponse,
    summary="Pobierz aktywne pozycje portfela dla Home Assistant",
    description=(
        "HA7b udostępnia kontrolowany, read-only widok aktywnych pozycji użytkownika "
        "źródłowego jawnie przypisanego do konta Home Assistant. Endpoint zwraca "
        "ticker, nazwę, rynek, walutę, ilość, ceny, wartość i wynik pozycji, ale nie "
        "zwraca numerów rachunków, historii transakcji, wpłat, zleceń ani innych "
        "danych operacyjnych."
    ),
    response_description="Kontrolowany widok aktywnych pozycji portfela.",
    operation_id="home_assistant.positions",
)
def home_assistant_positions(
    identity: Annotated[CurrentIdentity, Depends(home_assistant_reader)],
    api: Annotated[BackendAPI, Depends(get_backend_api)],
) -> HomeAssistantPositionsResponse:
    reader_user_id = int(identity.user["id"])
    source_user_id = api.home_assistant_source_user_id(reader_user_id)
    if source_user_id is None:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Brak aktywnego grantu danych dla Home Assistant.",
        )

    portfolio = api.portfolio_summary(user_id=int(source_user_id))
    source_positions = list(portfolio.get("positions") or [])

    grouped: dict[tuple[str, str], dict] = {}

    for item in source_positions:
        ticker = str(item.get("ticker_full") or item.get("ticker") or "").strip()
        market = str(item.get("market") or "").strip()
        if not ticker:
            continue

        key = (market.upper(), ticker.upper())
        shares = float(item.get("shares") or 0.0)
        average_price = float(item.get("average_price") or 0.0)
        current_price = float(item.get("current_price") or 0.0)
        value_pln = float(item.get("value_pln") or 0.0)
        unrealized_pln = float(item.get("unrealized_pln") or 0.0)
        weight = float(item.get("position_weight_pct") or 0.0)
        quote_time = str(item.get("quote_time") or "")

        row = grouped.get(key)
        if row is None:
            grouped[key] = {
                "ticker": ticker,
                "name": str(item.get("name") or ""),
                "market": market,
                "currency": str(item.get("currency") or ""),
                "shares": shares,
                "cost_sum": shares * average_price,
                "current_price": current_price,
                "value_pln": value_pln,
                "unrealized_pln": unrealized_pln,
                "position_weight_pct": weight,
                "sector": str(item.get("sector") or ""),
                "quote_time": quote_time,
            }
            continue

        row["shares"] += shares
        row["cost_sum"] += shares * average_price
        row["value_pln"] += value_pln
        row["unrealized_pln"] += unrealized_pln
        row["position_weight_pct"] += weight
        if quote_time and (not row["quote_time"] or quote_time > row["quote_time"]):
            row["quote_time"] = quote_time
            row["current_price"] = current_price

    positions = []
    for row in grouped.values():
        shares = float(row["shares"])
        average_price = float(row["cost_sum"]) / shares if shares else 0.0
        invested_cost = float(row["value_pln"]) - float(row["unrealized_pln"])
        return_pct = (float(row["unrealized_pln"]) / invested_cost * 100.0) if invested_cost else 0.0
        positions.append(
            HomeAssistantPositionItem(
                ticker=str(row["ticker"]),
                name=str(row["name"]),
                market=str(row["market"]),
                currency=str(row["currency"]),
                shares=shares,
                average_price=average_price,
                current_price=float(row["current_price"]),
                value_pln=float(row["value_pln"]),
                unrealized_pln=float(row["unrealized_pln"]),
                return_pct=return_pct,
                position_weight_pct=float(row["position_weight_pct"]),
                sector=str(row["sector"]),
                quote_time=str(row["quote_time"]),
            )
        )

    positions.sort(key=lambda item: (item.market.upper(), -item.value_pln, item.ticker.upper()))

    return HomeAssistantPositionsResponse(
        status="ok",
        service="inwestor-home-assistant",
        foundation="HA7b",
        read_only=True,
        reader_user_id=reader_user_id,
        source_user_id=int(source_user_id),
        positions=positions,
    )

@router.get(
    "/watchlist",
    response_model=HomeAssistantWatchlistResponse,
    summary="Pobierz Ulubione dla Home Assistant",
    description=(
        "HA7n udostępnia kontrolowany, read-only widok grupy Ulubione użytkownika "
        "źródłowego przypisanego do konta Home Assistant. Endpoint zwraca wyłącznie "
        "publiczne dane identyfikacyjne i rynkowe instrumentu; nie ujawnia poziomów "
        "zakupu, fair value, stop loss, take profit, target weight ani notatek."
    ),
    response_description="Bezpieczny widok grupy Ulubione.",
    operation_id="home_assistant.watchlist",
)
def home_assistant_watchlist(
    identity: Annotated[CurrentIdentity, Depends(home_assistant_reader)],
    api: Annotated[BackendAPI, Depends(get_backend_api)],
) -> HomeAssistantWatchlistResponse:
    reader_user_id = int(identity.user["id"])
    source_user_id = api.home_assistant_source_user_id(reader_user_id)
    if source_user_id is None:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Brak aktywnego grantu danych dla Home Assistant.",
        )

    source_items = list(
        _ha_favorite_watchlist_items(api, int(source_user_id))
    )
    items: list[HomeAssistantWatchlistItem] = []
    for item in source_items:
        if not isinstance(item, dict):
            continue
        ticker = str(item.get("ticker") or "").strip()
        market = str(item.get("market") or "").strip()
        if not ticker or not market:
            continue
        items.append(
            HomeAssistantWatchlistItem(
                ticker=ticker,
                name=str(item.get("name") or ""),
                market=market,
                currency=str(item.get("currency") or ""),
                current_price=float(item.get("current_price") or 0.0),
                sector=str(item.get("sector") or ""),
                quote_time=str(item.get("quote_time") or ""),
            )
        )

    items.sort(key=lambda item: (item.market.upper(), item.ticker.upper()))
    return HomeAssistantWatchlistResponse(
        status="ok",
        service="inwestor-home-assistant",
        foundation="HA7k",
        read_only=True,
        reader_user_id=reader_user_id,
        source_user_id=int(source_user_id),
        items=items,
    )


def _ha9_buy_signal_item(item: dict) -> HomeAssistantBuySignalItem | None:
    signal = str(item.get("signal") or "").strip().upper()
    if signal not in {"KUP 1", "KUP 2", "KUP 3"}:
        return None

    ticker = str(item.get("ticker") or "").strip()
    market = str(item.get("market") or "").strip()
    if not ticker or not market:
        return None

    return HomeAssistantBuySignalItem(
        ticker=ticker,
        name=str(item.get("name") or ticker),
        market=market,
        currency=str(item.get("currency") or ""),
        current_price=float(item.get("current_price") or 0.0),
        quote_time=str(item.get("quote_time") or ""),
        signal=signal,
    )


@router.get(
    "/buy-signals",
    response_model=HomeAssistantBuySignalsResponse,
    summary="Pobierz aktywne sygnały KUP 1 / KUP 2 / KUP 3 dla Home Assistant",
    description=(
        "HA9a udostępnia dynamiczny, read-only widok aktualnych sygnałów zakupowych "
        "wyliczonych przez Inwestora dla aktywnej Watchlisty użytkownika źródłowego. "
        "Home Assistant nie wylicza sygnałów i nie otrzymuje prywatnych poziomów "
        "buy1/buy2/buy3, stop loss, take profit, fair value, target weight ani notatek."
    ),
    response_description="Aktualne sygnały zakupowe pogrupowane według poziomu.",
    operation_id="home_assistant.buy_signals",
)
def home_assistant_buy_signals(
    identity: Annotated[CurrentIdentity, Depends(home_assistant_reader)],
    api: Annotated[BackendAPI, Depends(get_backend_api)],
) -> HomeAssistantBuySignalsResponse:
    reader_user_id = int(identity.user["id"])
    source_user_id = api.home_assistant_source_user_id(reader_user_id)
    if source_user_id is None:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Brak aktywnego grantu danych dla Home Assistant.",
        )

    groups: dict[str, list[HomeAssistantBuySignalItem]] = {
        "KUP 1": [],
        "KUP 2": [],
        "KUP 3": [],
    }
    source_items = list(
        api.watchlist_items(enabled_only=True, user_id=int(source_user_id)) or []
    )
    for raw in source_items:
        if not isinstance(raw, dict):
            continue
        item = _ha9_buy_signal_item(raw)
        if item is None:
            continue
        groups[item.signal].append(item)

    for items in groups.values():
        items.sort(key=lambda item: (item.market.upper(), item.ticker.upper()))

    counts = {key: len(value) for key, value in groups.items()}
    return HomeAssistantBuySignalsResponse(
        status="ok",
        service="inwestor-home-assistant",
        foundation="HA9a",
        read_only=True,
        reader_user_id=reader_user_id,
        source_user_id=int(source_user_id),
        total=sum(counts.values()),
        counts=counts,
        kup1=groups["KUP 1"],
        kup2=groups["KUP 2"],
        kup3=groups["KUP 3"],
    )



# HA9d.1 — durable buy-signal transition feed for Home Assistant
@router.get(
    "/buy-signal-events",
    response_model=dict,
    summary="Pobierz trwałe zdarzenia zmian sygnałów kupna dla Home Assistant",
    description=(
        "HA9d.1 udostępnia read-only historię kanonicznych przejść sygnałów "
        "utworzoną i zdeduplikowaną przez Inwestora. Parametr after_id pozwala "
        "pobierać tylko zdarzenia nowsze od ostatnio obsłużonego identyfikatora."
    ),
    operation_id="home_assistant.buy_signal_events",
)
def home_assistant_buy_signal_events(
    identity: Annotated[CurrentIdentity, Depends(home_assistant_reader)],
    api: Annotated[BackendAPI, Depends(get_backend_api)],
    after_id: int = 0,
    limit: int = 100,
) -> dict:
    reader_user_id = int(identity.user["id"])
    source_user_id = api.home_assistant_source_user_id(reader_user_id)
    if source_user_id is None:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Brak aktywnego grantu danych dla Home Assistant.",
        )

    selected_after_id = max(0, int(after_id))
    selected_limit = max(1, min(int(limit), 500))
    raw_events = list(
        api.buy_signal_events_after_id(
            user_id=int(source_user_id),
            after_id=selected_after_id,
            limit=selected_limit,
        ) or []
    )

    events = []
    allowed = {"CZEKAJ", "KUP 1", "KUP 2", "KUP 3"}
    for raw in raw_events:
        if not isinstance(raw, dict):
            continue
        event_id = int(raw.get("id") or 0)
        before = str(raw.get("from_signal") or "").strip().upper()
        after = str(raw.get("to_signal") or "").strip().upper()
        if before not in allowed or after not in allowed or before == after:
            continue
        ticker = str(raw.get("ticker") or "").strip()
        market = str(raw.get("market") or "").strip()
        if not ticker or not market:
            continue
        events.append({
            "id": event_id,
            "event_key": str(raw.get("event_key") or ""),
            "ticker": ticker,
            "name": str(raw.get("name") or ticker),
            "market": market,
            "currency": str(raw.get("currency") or ""),
            "from_signal": before,
            "to_signal": after,
            "current_price": float(raw.get("current_price") or 0.0),
            "quote_time": str(raw.get("quote_time") or ""),
            "created_at": str(raw.get("created_at") or ""),
        })

    events.sort(key=lambda item: item["id"])
    latest_event_id = max([selected_after_id] + [int(item["id"]) for item in events])

    return {
        "status": "ok",
        "service": "inwestor-home-assistant",
        "foundation": "HA9d.1",
        "read_only": True,
        "reader_user_id": reader_user_id,
        "source_user_id": int(source_user_id),
        "after_id": selected_after_id,
        "count": len(events),
        "latest_event_id": latest_event_id,
        "events": events,
    }



# HA10a — durable report-publication feed for Home Assistant
@router.get(
    "/report-events", response_model=dict,
    summary="Pobierz trwałe zdarzenia publikacji raportów dla Home Assistant",
    description=(
        "HA10a udostępnia chronologiczny, trwały i deduplikowany feed publikacji "
        "raportów przypisanych do użytkownika źródłowego Home Assistant. Endpoint "
        "jest wyłącznie read-only, obsługuje after_id i nie ujawnia prywatnych "
        "danych innych użytkowników."
    ),
    response_description="Trwałe zdarzenia publikacji raportów dla Home Assistant.",
    operation_id="home_assistant.report_events",
)
def home_assistant_report_events(
    identity: Annotated[CurrentIdentity, Depends(home_assistant_reader)],
    api: Annotated[BackendAPI, Depends(get_backend_api)],
    after_id: int = 0, limit: int = 100,
) -> dict:
    reader_user_id=int(identity.user["id"])
    source_user_id=api.home_assistant_source_user_id(reader_user_id)
    if source_user_id is None:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Brak aktywnego grantu danych dla Home Assistant.")
    selected_after_id=max(0,int(after_id)); selected_limit=max(1,min(int(limit),500))
    raw_events=list(api.report_notification_events_after_id(
        user_id=int(source_user_id),after_id=selected_after_id,limit=selected_limit) or [])
    events=[]
    for raw in raw_events:
        if not isinstance(raw,dict): continue
        ticker=str(raw.get("ticker") or "").strip(); event_id=int(raw.get("id") or 0)
        if not ticker or event_id<=0: continue
        events.append({
            "id":event_id,"event_key":str(raw.get("event_key") or ""),"ticker":ticker,
            "company_name":str(raw.get("company_name") or ticker),"event_date":str(raw.get("event_date") or ""),
            "published_at":str(raw.get("published_at") or ""),"title":str(raw.get("title") or ""),
            "url":str(raw.get("url") or ""),"source":str(raw.get("source") or ""),
            "created_at":str(raw.get("created_at") or "")})
    events.sort(key=lambda x:x["id"])
    latest_event_id=max([selected_after_id]+[int(x["id"]) for x in events])
    return {"status":"ok","service":"inwestor-home-assistant","foundation":"HA10a","read_only":True,
            "reader_user_id":reader_user_id,"source_user_id":int(source_user_id),
            "after_id":selected_after_id,"count":len(events),"latest_event_id":latest_event_id,"events":events}



# HA11b — canonical upcoming reports for Home Assistant.
def _ha11b_upcoming_reports(api: BackendAPI, *, user_id: int, days: int = 7) -> dict:
    from datetime import date, timedelta
    from app.services.report_center import build_report_center

    connection = getattr(api, "connection", None)
    horizon_days = max(1, min(int(days or 7), 90))
    if connection is None:
        return {"status":"ok","foundation":"HA11b","read_only":True,
                "source_user_id":int(user_id),"horizon_days":horizon_days,
                "count":0,"items":[]}

    today = date.today()
    end = today + timedelta(days=horizon_days)
    try:
        watchlist_items = api.watchlist_items(user_id=int(user_id), enabled_only=True)
    except TypeError as exc:
        if "user_id" not in str(exc):
            raise
        watchlist_items = api.watchlist_items(enabled_only=True)

    watchlist_tickers = {
        str(item.get("ticker") or "").strip().upper()
        for item in (watchlist_items or [])
        if bool(item.get("enabled", True)) and str(item.get("ticker") or "").strip()
    }
    report_center = build_report_center(
        connection, user_id=int(user_id), watchlist_tickers=watchlist_tickers
    )

    items = []
    for raw in report_center.get("items") or []:
        if bool(raw.get("missing_date")):
            continue
        raw_date = str(raw.get("event_date") or "")[:10]
        try:
            event_day = date.fromisoformat(raw_date)
        except ValueError:
            continue
        if event_day < today or event_day > end or bool(raw.get("has_publication")):
            continue
        ticker = str(raw.get("ticker") or "").strip().upper()
        if not ticker:
            continue
        items.append({
            "ticker": ticker,
            "company_name": str(raw.get("company_name") or ticker),
            "event_date": raw_date,
            "days_until": (event_day - today).days,
            "status": str(raw.get("status") or ""),
            "source": str(raw.get("source") or ""),
            "in_portfolio": bool(raw.get("in_portfolio")),
            "in_watchlist": bool(raw.get("in_watchlist")),
            "mine": bool(raw.get("mine")),
        })

    items.sort(key=lambda item: (item["event_date"], item["ticker"]))
    return {"status":"ok","foundation":"HA11b","read_only":True,
            "source_user_id":int(user_id),"horizon_days":horizon_days,
            "count":len(items),"items":items}


@router.get(
    "/upcoming-reports",
    response_model=dict,
    summary="Nadchodzące raporty dla Home Assistant",
    description="Zwraca nadchodzące raporty finansowe z kanonicznego Report Center dla danych udostępnionych Home Assistant.",
)
def home_assistant_upcoming_reports(
    identity: Annotated[CurrentIdentity, Depends(get_current_identity)],
    api: Annotated[BackendAPI, Depends(get_backend_api)],
    days: int = 7,
) -> dict:
    reader_user_id = int(identity.user["id"])
    source_user_id = api.home_assistant_source_user_id(reader_user_id)
    if source_user_id is None:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Brak aktywnego grantu danych dla Home Assistant.",
        )
    return _ha11b_upcoming_reports(
        api, user_id=int(source_user_id), days=days
    )
@router.get(
    "/dividend-calendar",
    response_model=dict,
    summary="Kalendarz dywidend dla Home Assistant",
    description=(
        "Zwraca kalendarz nadchodzących dywidend z Dividend Center "
        "dla danych udostępnionych Home Assistant."
    ),
)
def home_assistant_dividend_calendar(
    identity: Annotated[CurrentIdentity, Depends(get_current_identity)],
    api: Annotated[BackendAPI, Depends(get_backend_api)],
    days: int = 60,
) -> dict:
    reader_user_id = int(identity.user["id"])
    source_user_id = api.home_assistant_source_user_id(reader_user_id)

    if source_user_id is None:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Brak aktywnego grantu danych dla Home Assistant.",
        )

    return _ha12a_dividend_calendar(
        api,
        user_id=int(source_user_id),
        days=days,
    )


# HA12c.1 — durable upcoming-dividend-right feed for Home Assistant.
@router.get("/dividend-events",response_model=dict,summary="Trwałe zdarzenia nadchodzących praw do dywidendy dla Home Assistant",description="Zwraca chronologiczny i deduplikowany feed nadchodzących praw do dywidendy dla posiadanych pozycji udostępnionych Home Assistant.",operation_id="home_assistant.dividend_events")
def home_assistant_dividend_events(identity: Annotated[CurrentIdentity, Depends(home_assistant_reader)],api: Annotated[BackendAPI, Depends(get_backend_api)],after_id: int = 0,limit: int = 100,notice_days: int = 7) -> dict:
    reader_user_id=int(identity.user["id"]); source_user_id=api.home_assistant_source_user_id(reader_user_id)
    if source_user_id is None: raise HTTPException(status_code=status.HTTP_403_FORBIDDEN,detail="Brak aktywnego grantu danych dla Home Assistant.")
    selected_after_id=max(0,int(after_id)); selected_limit=max(1,min(int(limit),500)); selected_notice_days=max(0,min(int(notice_days),90))
    api.dividend_notification_reconcile(user_id=int(source_user_id),notice_days=selected_notice_days)
    raw_events=list(api.dividend_notification_events_after_id(user_id=int(source_user_id),after_id=selected_after_id,limit=selected_limit) or [])
    events=[]
    for raw in raw_events:
        if not isinstance(raw,dict): continue
        event_id=int(raw.get("id") or 0); ticker=str(raw.get("ticker") or "").strip().upper(); event_type=str(raw.get("event_type") or "").strip().upper()
        if event_id<=0 or not ticker or event_type!="RIGHTS_UPCOMING": continue
        events.append({"id":event_id,"event_key":str(raw.get("event_key") or ""),"event_type":event_type,"ticker":ticker,"company_name":str(raw.get("company_name") or ticker),"event_date":str(raw.get("event_date") or ""),"payment_date":str(raw.get("payment_date") or ""),"amount_per_share":raw.get("amount_per_share"),"dividend_yield":raw.get("dividend_yield"),"currency":str(raw.get("currency") or ""),"account_type":str(raw.get("account_type") or ""),"shares":raw.get("shares"),"expected_gross":raw.get("expected_gross"),"days_until":int(raw.get("days_until") or 0),"created_at":str(raw.get("created_at") or "")})
    events.sort(key=lambda x:x["id"]); latest_event_id=max([selected_after_id]+[int(x["id"]) for x in events])
    return {"status":"ok","service":"inwestor-home-assistant","foundation":"HA12c.1","read_only":True,"reader_user_id":reader_user_id,"source_user_id":int(source_user_id),"notice_days":selected_notice_days,"after_id":selected_after_id,"count":len(events),"latest_event_id":latest_event_id,"events":events}


# HA12a.1 — canonical dividend calendar for Home Assistant.
def _ha12a_dividend_calendar(
    api: BackendAPI,
    *,
    user_id: int,
    days: int = 60,
) -> dict:
    from datetime import date, timedelta

    connection = getattr(api, "connection", None)

    horizon_days = max(1, min(int(days or 60), 365))

    if connection is None:
        return {
            "status": "ok",
            "foundation": "HA12a",
            "read_only": True,
            "source_user_id": int(user_id),
            "horizon_days": horizon_days,
            "count": 0,
            "items": [],
        }

    today = date.today()
    end = today + timedelta(days=horizon_days)

    forecast = build_dividend_forecast(
        connection,
        user_id=int(user_id),
        today=today,
    )

    items = []

    for raw in forecast.get("items") or []:
        raw_date = str(raw.get("last_buy_with_right") or "")[:10]

        try:
            event_day = date.fromisoformat(raw_date)
        except ValueError:
            continue

        if event_day < today or event_day > end:
            continue

        items.append(
            {
                "ticker": str(raw.get("ticker") or ""),
                "company_name": str(raw.get("company_name") or ""),
                "event_date": raw_date,
                "payment_date": str(raw.get("payment_date") or ""),
                "days_until": (event_day - today).days,
                "amount_per_share": raw.get("amount_per_share"),
                "dividend_yield": raw.get("dividend_yield"),
                "currency": str(raw.get("currency") or ""),
                "owned": bool(raw.get("owned")),
                "shares": raw.get("shares"),
                "expected_gross": raw.get("expected_gross"),
                "account_type": str(raw.get("account_type") or ""),
                "status": str(raw.get("status") or ""),
            }
        )

    items.sort(key=lambda x: (x["event_date"], x["ticker"]))

    return {
        "status": "ok",
        "foundation": "HA12a",
        "read_only": True,
        "source_user_id": int(user_id),
        "horizon_days": horizon_days,
        "count": len(items),
        "items": items,
    }
# HA11a FIX3 — concrete report assessment from canonical Report Center.
_HA11A_REPORT_RATING_PRESENTATION = {
    "BARDZO DOBRY": (5, "Bardzo dobre"),
    "DOBRY": (4, "Dobre"),
    "MIESZANY": (3, "Mieszane"),
    "SŁABY": (2, "Słabe"),
    "BARDZO SŁABY": (1, "Bardzo słabe"),
}


def _ha11a_report_presentation(assessment: dict | None) -> dict:
    assessment = assessment if isinstance(assessment, dict) else {}
    rating = str(assessment.get("rating") or "BRAK DANYCH").strip().upper()
    score = assessment.get("score")
    if score is None or rating not in _HA11A_REPORT_RATING_PRESENTATION:
        return {
            "score": None,
            "max_score": assessment.get("max_score"),
            "rating": rating or "BRAK DANYCH",
            "stars": 0,
            "stars_text": "☆☆☆☆☆",
            "assessment": "Brak oceny raportu",
            "coverage_pct": assessment.get("coverage_pct"),
            "strengths": list(assessment.get("strengths") or []),
            "weaknesses": list(assessment.get("weaknesses") or []),
            "method": str(assessment.get("method") or ""),
        }

    stars, label = _HA11A_REPORT_RATING_PRESENTATION[rating]
    return {
        "score": round(float(score), 1),
        "max_score": round(float(assessment["max_score"]), 1)
            if assessment.get("max_score") is not None else 10.0,
        "rating": rating,
        "stars": stars,
        "stars_text": "★" * stars + "☆" * (5 - stars),
        "assessment": label,
        "coverage_pct": round(float(assessment["coverage_pct"]), 1)
            if assessment.get("coverage_pct") is not None else None,
        "strengths": [str(x) for x in (assessment.get("strengths") or []) if str(x).strip()],
        "weaknesses": [str(x) for x in (assessment.get("weaknesses") or []) if str(x).strip()],
        "method": str(assessment.get("method") or ""),
    }


def _ha11a_report_assessment(api: BackendAPI, *, ticker: str, event_date: str) -> dict:
    connection = getattr(api, "connection", None)
    if connection is None:
        return {}
    try:
        from app.services.report_center import (
            _financial_statement_summary,
            _gpw_official_statement_from_overrides,
        )
        statement = _financial_statement_summary(
            connection,
            ticker=str(ticker or "").strip().upper(),
            event_date=str(event_date or "").strip(),
        )
        if statement is None:
            statement = _gpw_official_statement_from_overrides(
                connection,
                ticker=str(ticker or "").strip().upper(),
                event_date=str(event_date or "").strip(),
            )
        if not isinstance(statement, dict):
            return {}
        assessment = statement.get("assessment")
        return assessment if isinstance(assessment, dict) else {}
    except Exception:
        return {}


def _ha11a_recent_reports(api: BackendAPI, source_user_id: int, limit: int = 10) -> dict:
    selected_limit = max(1, min(int(limit), 20))
    raw_events = list(api.report_notification_events_after_id(
        user_id=int(source_user_id), after_id=0, limit=500
    ) or [])
    # HA11a_REPORT_SORT_FIX1: order the card by publication date, not notification ID.
    # Event IDs still govern push notification cursors and are not changed here.
    raw_events.sort(
        key=lambda item: (
            str(item.get("published_at") or item.get("event_date") or "").strip(),
            int(item.get("id") or 0),
        ) if isinstance(item, dict) else ("", 0),
        reverse=True,
    )

    items = []
    for raw in raw_events:
        if not isinstance(raw, dict):
            continue
        ticker = str(raw.get("ticker") or "").strip().upper()
        event_date = str(raw.get("event_date") or "").strip()
        if not ticker:
            continue

        presentation = _ha11a_report_presentation(
            _ha11a_report_assessment(api, ticker=ticker, event_date=event_date)
        )
        items.append({
            "id": int(raw.get("id") or 0),
            "ticker": ticker,
            "company_name": str(raw.get("company_name") or ticker),
            "event_date": event_date,
            "published_at": str(raw.get("published_at") or ""),
            "title": str(raw.get("title") or ""),
            "url": str(raw.get("url") or ""),
            "source": str(raw.get("source") or ""),
            **presentation,
        })
        if len(items) >= selected_limit:
            break

    return {
        "status": "ok",
        "service": "inwestor-home-assistant",
        "foundation": "HA11a",
        "assessment_source": "REPORT_CENTER_ACTUAL_FINANCIALS",
        "read_only": True,
        "source_user_id": int(source_user_id),
        "count": len(items),
        "items": items,
    }


@router.get(
    "/recent-reports",
    response_model=dict,
    summary="Pobierz ostatnie raporty z oceną Inwestora dla Home Assistant",
    description=(
        "HA11a zwraca ostatnie publikacje raportów użytkownika źródłowego wraz "
        "z automatyczną oceną konkretnego raportu z Report Center. Gwiazdki są "
        "prezentacją oceny rzeczywistych wyników finansowych; Home Assistant niczego "
        "inwestycyjnego nie wylicza."
    ),
    response_description="Ostatnie raporty z automatyczną oceną Report Center.",
    operation_id="home_assistant.recent_reports",
)
def home_assistant_recent_reports(
    identity: Annotated[CurrentIdentity, Depends(home_assistant_reader)],
    api: Annotated[BackendAPI, Depends(get_backend_api)],
    limit: int = 10,
) -> dict:
    reader_user_id = int(identity.user["id"])
    source_user_id = api.home_assistant_source_user_id(reader_user_id)
    if source_user_id is None:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Brak aktywnego grantu danych dla Home Assistant.",
        )
    payload = _ha11a_recent_reports(api, int(source_user_id), limit=limit)
    payload["reader_user_id"] = reader_user_id
    return payload


def _ha_sensor_items(summary: dict) -> list[HomeAssistantSensorItem]:
    """Map internal aggregates to the stable HA5c sensor contract."""
    definitions = (
        ("portfolio_value", "Wartość portfela", "value_pln", "PLN", 2),
        ("net_worth", "Wartość netto", "net_worth_pln", "PLN", 2),
        ("cash_available", "Dostępna gotówka", "available_cash_pln", "PLN", 2),
        ("gain", "Wynik portfela", "gain_pln", "PLN", 2),
        ("gain_pct", "Wynik portfela procentowo", "gain_pct", "%", 2),
        ("position_count", "Liczba pozycji", "position_count", "count", 0),
    )
    items: list[HomeAssistantSensorItem] = []
    for key, name, source_key, unit, precision in definitions:
        raw = summary.get(source_key, 0)
        value: float | int = int(raw or 0) if precision == 0 else round(float(raw or 0.0), precision)
        items.append(HomeAssistantSensorItem(
            key=key, name=name, value=value, unit=unit, precision=precision
        ))
    return items


@router.get(
    "/sensors",
    response_model=HomeAssistantSensorsResponse,
    summary="Pobierz stabilny zestaw sensorów portfela dla Home Assistant",
    description=(
        "HA5c mapuje bezpieczne agregaty HA5b na mały, stabilny kontrakt sensorów. "
        "Endpoint jest wyłącznie read-only, wymaga Bearer API tokenu użytkownika "
        "READONLY oraz aktywnego grantu danych. Nie zwraca tickerów, pozycji, "
        "rachunków ani transakcji."
    ),
    response_description="Stabilne sensory portfela przeznaczone dla Home Assistant.",
    operation_id="home_assistant.sensors",
)
def home_assistant_sensors(
    identity: Annotated[CurrentIdentity, Depends(home_assistant_reader)],
    api: Annotated[BackendAPI, Depends(get_backend_api)],
) -> HomeAssistantSensorsResponse:
    reader_user_id = int(identity.user["id"])
    source_user_id = api.home_assistant_source_user_id(reader_user_id)
    if source_user_id is None:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Brak aktywnego grantu danych dla Home Assistant.",
        )
    portfolio = api.portfolio_summary(user_id=int(source_user_id))
    summary = dict(portfolio.get("summary") or {})
    return HomeAssistantSensorsResponse(
        status="ok",
        service="inwestor-home-assistant",
        foundation="HA5c",
        read_only=True,
        reader_user_id=reader_user_id,
        source_user_id=int(source_user_id),
        sensors=_ha_sensor_items(summary),
    )



# HA8a — Entity Foundation
def _ha8_slug(value: str) -> str:
    return re.sub(r"[^a-z0-9]+","_",str(value or "").strip().lower()).strip("_") or "unknown"

def _ha8_entity(key,name,state,unit="",attributes=None):
    return {"entity_key":key,"name":name,"state":state,"unit":unit,
            "attributes":dict(attributes or {})}

def _ha8_entity_ticker(ticker: str, market: str) -> str:
    value=str(ticker or "").strip().upper()
    market=str(market or "").strip().upper()
    if market=="GPW" and value.endswith(".PL"):
        value=value[:-3]
    elif market=="USA" and value.endswith(".US"):
        value=value[:-3]
    return value

@router.get(
    "/entities", response_model=dict,
    summary="Pobierz katalog encji Inwestora dla Home Assistant",
    description="HA8a: stabilny read-only katalog encji portfela, pozycji i Ulubionych.",
    operation_id="home_assistant.entities",
)
def home_assistant_entities(
    identity: Annotated[CurrentIdentity, Depends(home_assistant_reader)],
    api: Annotated[BackendAPI, Depends(get_backend_api)],
) -> dict:
    reader=int(identity.user["id"])
    source=api.home_assistant_source_user_id(reader)
    if source is None:
        raise HTTPException(status_code=403,detail="Brak aktywnego grantu danych dla Home Assistant.")
    portfolio=api.portfolio_summary(user_id=int(source))
    entities=[]
    for x in _ha_sensor_items(dict(portfolio.get("summary") or {})):
        entities.append(_ha8_entity(f"inwestor_{x.key}",f"Inwestor — {x.name}",x.value,
                                    "" if x.unit=="count" else x.unit,
                                    {"scope":"portfolio","precision":x.precision}))
    pos=home_assistant_positions(identity=identity,api=api)
    occupied=set()
    for x in pos.positions:
        ticker=str(x.ticker or "").strip(); market=str(x.market or "").strip().upper()
        if not ticker or not market: continue
        occupied.add((market,ticker.upper()))
        pre=f"inwestor_{_ha8_slug(_ha8_entity_ticker(ticker, market))}_{_ha8_slug(market)}"
        a={"scope":"position","entity_role":"portfolio","ticker":ticker,"market":market,"name":x.name,
           "currency":x.currency,"sector":x.sector,"quote_time":x.quote_time,
           "shares":x.shares,"average_price":x.average_price,
           "current_price":round(float(x.current_price),6),
           "value_pln":round(float(x.value_pln),2),
           "unrealized_pln":round(float(x.unrealized_pln),2),
           "return_pct":round(float(x.return_pct),2),
           "position_weight_pct":round(float(x.position_weight_pct),2)}
        entities += [
          _ha8_entity(pre+"_price",ticker+" — kurs",round(float(x.current_price),6),x.currency,
                      {**a,"metric":"price"}),
          _ha8_entity(pre+"_position_value",ticker+" — wartość pozycji",round(float(x.value_pln),2),"PLN",
                      {**a,"metric":"position_value"}),
          _ha8_entity(pre+"_profit_loss",ticker+" — wynik pozycji",round(float(x.unrealized_pln),2),"PLN",
                      {**a,"metric":"profit_loss"}),
          _ha8_entity(pre+"_return_pct",ticker+" — stopa zwrotu",round(float(x.return_pct),2),"%",
                      {**a,"metric":"return_pct"}),
          _ha8_entity(pre+"_allocation",ticker+" — udział w portfelu",round(float(x.position_weight_pct),2),"%",
                      {**a,"metric":"allocation"}),
        ]
    fav=home_assistant_watchlist(identity=identity,api=api)
    for x in fav.items:
        ticker=str(x.ticker or "").strip(); market=str(x.market or "").strip().upper()
        if not ticker or not market or (market,ticker.upper()) in occupied: continue
        pre=f"inwestor_{_ha8_slug(_ha8_entity_ticker(ticker, market))}_{_ha8_slug(market)}"
        entities.append(_ha8_entity(pre+"_price",ticker+" — kurs",round(float(x.current_price),6),x.currency,
          {"scope":"watchlist","entity_role":"watchlist","metric":"price",
           "ticker":ticker,"market":market,"name":x.name,
           "currency":x.currency,"sector":x.sector,"quote_time":x.quote_time,
           "current_price":round(float(x.current_price),6)}))
    entities.sort(key=lambda x:x["entity_key"])
    return {"status":"ok","service":"inwestor-home-assistant","foundation":"HA8a",
            "read_only":True,"reader_user_id":reader,"source_user_id":int(source),
            "count":len(entities),"entities":entities}


def _ha_report_notifications(api: BackendAPI, source_user_id: int) -> dict:
    connection = getattr(api, "connection", None)
    if connection is None:
        raise HTTPException(status_code=503, detail="Database connection unavailable.")

    watchlist_items = list(
        api.watchlist_items(enabled_only=True, user_id=int(source_user_id)) or []
    )
    watchlist_tickers = {
        str(item.get("ticker") or "").strip().upper()
        for item in watchlist_items
        if isinstance(item, dict) and str(item.get("ticker") or "").strip()
    }

    report = build_report_center(
        connection,
        user_id=int(source_user_id),
        watchlist_tickers=watchlist_tickers,
    )

    from datetime import date

    today = date.today()
    items = []
    for item in list(report.get("items") or []):
        if not isinstance(item, dict) or not bool(item.get("mine")):
            continue
        if bool(item.get("missing_date")):
            continue

        raw_date = str(item.get("event_date") or "")[:10]
        try:
            event_day = date.fromisoformat(raw_date)
        except ValueError:
            continue

        days = (event_day - today).days
        ticker = str(item.get("ticker") or "")
        company_name = str(item.get("company_name") or ticker)

        if 0 <= days <= 3:
            items.append({
                "kind": "UPCOMING_REPORT",
                "ticker": ticker,
                "company_name": company_name,
                "event_date": raw_date,
                "days": days,
                "period_end": "",
                "message": (
                    f"{ticker} publikuje raport dzisiaj."
                    if days == 0
                    else f"{ticker} publikuje raport za {days} dni."
                ),
            })

        if bool(item.get("has_financial_statement")) and -30 <= days < 0:
            statement = item.get("financial_statement")
            period_end = (
                str(statement.get("period_end") or "")
                if isinstance(statement, dict)
                else ""
            )
            items.append({
                "kind": "RESULTS_AVAILABLE",
                "ticker": ticker,
                "company_name": company_name,
                "event_date": raw_date,
                "days": days,
                "period_end": period_end,
                "message": f"{ticker} — nowe wyniki są dostępne.",
            })

    items.sort(
        key=lambda item: (
            0 if item["kind"] == "UPCOMING_REPORT" else 1,
            abs(int(item["days"])),
            str(item["ticker"]).upper(),
        )
    )
    return {
        "status": "ok",
        "service": "inwestor-home-assistant",
        "foundation": "RC1.3b",
        "read_only": True,
        "source_user_id": int(source_user_id),
        "count": len(items[:10]),
        "items": items[:10],
    }


@router.get(
    "/report-notifications",
    response_model=dict,
    summary="Pobierz powiadomienia o raportach dla Home Assistant",
    description=(
        "RC1.3b zwraca wyłącznie potwierdzone terminy raportów z najbliższych "
        "3 dni oraz faktycznie dostępne wyniki z ostatnich 30 dni dla użytkownika "
        "źródłowego jawnie udostępnionego czytnikowi Home Assistant. Endpoint "
        "jest read-only i nie przewiduje ani nie estymuje dat publikacji."
    ),
    response_description="Powiadomienia o potwierdzonych raportach i dostępnych wynikach.",
    operation_id="home_assistant.report_notifications",
)
def home_assistant_report_notifications(
    identity: Annotated[CurrentIdentity, Depends(home_assistant_reader)],
    api: Annotated[BackendAPI, Depends(get_backend_api)],
) -> dict:
    reader_user_id = int(identity.user["id"])
    source_user_id = api.home_assistant_source_user_id(reader_user_id)
    if source_user_id is None:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Brak aktywnego grantu danych dla Home Assistant.",
        )
    payload = _ha_report_notifications(api, int(source_user_id))
    payload["reader_user_id"] = reader_user_id
    return payload


def _ha10d1_has_refresh_opportunity(now, started_at, market: str) -> bool:
    """True when this scheduler runtime has already crossed a market refresh slot."""
    from datetime import datetime, timedelta, time
    from zoneinfo import ZoneInfo

    if started_at is None:
        return False
    warsaw = ZoneInfo("Europe/Warsaw")
    current = now.astimezone(warsaw)
    started = started_at.astimezone(warsaw)
    market = str(market or "").strip().upper()
    windows = {
        "GPW": (time(9, 0), time(17, 10)),
        "USA": (time(15, 30), time(22, 0)),
    }
    if market not in windows:
        return False
    window_start, window_end = windows[market]

    day = started.date()
    while day <= current.date():
        if day.weekday() < 5:
            start_dt = datetime.combine(day, window_start, tzinfo=warsaw)
            end_dt = datetime.combine(day, window_end, tzinfo=warsaw)
            lower = max(started, start_dt)
            upper = min(current - timedelta(minutes=5), end_dt)
            if lower <= upper:
                candidate = lower.replace(second=0, microsecond=0)
                remainder = candidate.minute % 15
                if remainder:
                    candidate += timedelta(minutes=15 - remainder)
                if candidate < lower:
                    candidate += timedelta(minutes=15)
                if candidate <= upper:
                    return True
        day += timedelta(days=1)
    return False


def _ha10d1_system_alerts(api: BackendAPI) -> dict:
    """Evaluate technical/freshness state in Inwestor; HA only presents it."""
    from datetime import datetime, timezone
    health = dict(api.health() or {})
    freshness = dict(api.home_assistant_freshness() or {})
    now = datetime.now(timezone.utc)
    try:
        from app.backend.scheduled_automation import scheduler_runtime_started_at
        scheduler_started_at = scheduler_runtime_started_at()
    except Exception:
        scheduler_started_at = None

    def age_hours(value: str):
        raw = str(value or "").strip()
        if not raw:
            return None
        try:
            dt = datetime.fromisoformat(raw.replace("Z", "+00:00"))
        except ValueError:
            return None
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return max(0.0, (now-dt.astimezone(timezone.utc)).total_seconds()/3600.0)

    alerts=[]
    database=str(health.get("database") or "UNKNOWN").strip().upper()
    if database != "OK":
        alerts.append({"code":"DATABASE_NOT_OK","severity":"CRITICAL","scope":"SYSTEM",
                       "message":f"Baza danych Inwestora: {database}."})

    full=dict(freshness.get("full_update") or {})
    full_age=age_hours(full.get("finished_at"))
    if full_age is None:
        alerts.append({"code":"FULL_UPDATE_UNKNOWN","severity":"WARNING","scope":"FULL",
                       "message":"Brak informacji o ostatniej udanej pełnej aktualizacji."})
    elif full_age > 48:
        alerts.append({"code":"FULL_UPDATE_STALE","severity":"WARNING","scope":"FULL",
                       "message":f"Ostatnia pełna aktualizacja ma {full_age:.1f} h."})

    for key,label in (("gpw","GPW"),("usa","USA")):
        item=dict(freshness.get(key) or {})
        st=str(item.get("status") or "UNKNOWN").upper()
        age=age_hours(item.get("finished_at"))
        failed=int(item.get("failed") or 0)
        if st == "UNKNOWN" or age is None:
            alerts.append({"code":f"{label}_QUOTES_UNKNOWN","severity":"WARNING","scope":label,
                           "message":f"Brak informacji o ostatniej aktualizacji notowań {label}."})
        elif st == "PARTIAL" or failed > 0:
            alerts.append({"code":f"{label}_QUOTES_PARTIAL","severity":"WARNING","scope":label,
                           "message":f"Ostatnia aktualizacja notowań {label} była częściowa."})
        elif age > 72 and _ha10d1_has_refresh_opportunity(now, scheduler_started_at, label):
            alerts.append({"code":f"{label}_QUOTES_STALE","severity":"WARNING","scope":label,
                           "message":f"Notowania {label} pozostają nieaktualne mimo aktywnego okna odświeżania ({age:.1f} h od ostatniego sukcesu)."})

    overall="OK"
    if any(x["severity"]=="CRITICAL" for x in alerts): overall="CRITICAL"
    elif alerts: overall="WARNING"
    return {"status":"ok","service":"inwestor-home-assistant","foundation":"HA10d.1",
            "read_only":True,"overall":overall,"alert_count":len(alerts),"alerts":alerts,
            "health":{"backend":"online","database":database,
                      "schema_version":int(health.get("schema_version") or 0)},
            "freshness":{k:dict(freshness.get(k) or {}) for k in ("full_update","gpw","usa")}}


@router.get(
    "/system-alerts",
    response_model=dict,
    summary="Pobierz oceniony stan techniczny i świeżość danych dla Home Assistant",
    description=("HA10d.1 ocenia health i freshness po stronie Inwestora. Home Assistant "
                 "otrzymuje gotowy stan OK/WARNING/CRITICAL i nie wylicza progów STALE."),
    operation_id="home_assistant.system_alerts",
)
def home_assistant_system_alerts(
    identity: Annotated[CurrentIdentity, Depends(home_assistant_reader)],
    api: Annotated[BackendAPI, Depends(get_backend_api)],
) -> dict:
    reader_user_id=int(identity.user["id"]); source_user_id=api.home_assistant_source_user_id(reader_user_id)
    if source_user_id is None: raise HTTPException(status_code=status.HTTP_403_FORBIDDEN,detail="Brak aktywnego grantu danych dla Home Assistant.")
    assessment=_ha10d1_system_alerts(api); api.reconcile_system_alert_history(user_id=int(source_user_id),assessment=assessment); return assessment


@router.get(
    "/health",
    response_model=HomeAssistantHealthResponse,
    summary="Sprawdź techniczny stan Inwestora dla Home Assistant",
    description=(
        "HA6b udostępnia wyłącznie bezpieczny stan techniczny backendu Inwestora. "
        "Endpoint wymaga Bearer API tokenu dedykowanego użytkownika READONLY. "
        "Nie zwraca pozycji, tickerów, rachunków, transakcji ani innych prywatnych "
        "danych inwestycyjnych."
    ),
    response_description="Techniczny stan backendu Inwestora dla Home Assistant.",
    operation_id="home_assistant.health",
)
def home_assistant_health(
    identity: Annotated[CurrentIdentity, Depends(home_assistant_reader)],
    api: Annotated[BackendAPI, Depends(get_backend_api)],
) -> HomeAssistantHealthResponse:
    del identity
    report = dict(api.health() or {})
    return HomeAssistantHealthResponse(
        status="ok",
        service="inwestor-home-assistant",
        foundation="HA6b",
        read_only=True,
        backend="online",
        database=str(report.get("database", "UNKNOWN")),
        version=API_VERSION,
        schema_version=int(report.get("schema_version", 0)),
        plugins=int(report.get("plugins", 0)),
    )

@router.get(
    "/freshness",
    response_model=HomeAssistantFreshnessResponse,
    summary="Pobierz czasy ostatnich aktualizacji dla Home Assistant",
    description=(
        "HA6c zwraca wyłącznie metadane ostatniego udanego FULL update i "
        "harmonogramowego odświeżenia notowań. Nie zwraca tickerów, pozycji, "
        "rachunków ani transakcji i nie narzuca progów STALE."
    ),
    response_description="Metadane ostatnich udanych aktualizacji.",
    operation_id="home_assistant.freshness",
)
def home_assistant_freshness(
    identity: Annotated[CurrentIdentity, Depends(home_assistant_reader)],
    api: Annotated[BackendAPI, Depends(get_backend_api)],
) -> HomeAssistantFreshnessResponse:
    del identity
    report = dict(api.home_assistant_freshness() or {})

    def source(name: str, *, default_scope: str = "") -> HomeAssistantFreshnessSource:
        item = dict(report.get(name) or {})
        return HomeAssistantFreshnessSource(
            status=str(item.get("status") or "UNKNOWN"),
            finished_at=str(item.get("finished_at") or ""),
            scope=str(item.get("scope") or default_scope),
            updated=int(item.get("updated") or 0),
            targets=int(item.get("targets") or 0),
            failed=int(item.get("failed") or 0),
            failed_items=[str(value) for value in list(item.get("failed_items") or [])],
        )

    return HomeAssistantFreshnessResponse(
        status="ok",
        service="inwestor-home-assistant",
        foundation="HA6d",
        read_only=True,
        full_update=source("full_update", default_scope="FULL"),
        quotes=source("quotes"),
        gpw=source("gpw", default_scope="GPW"),
        usa=source("usa", default_scope="USA"),
    )

# HA7e — Home Assistant Price History Foundation.
_HA_HISTORY_PERIOD_DAYS = {
    "1w": 7,
    "1m": 31,
    "3m": 93,
    "6m": 186,
    "1y": 366,
    "3y": 3 * 366,
    "5y": 5 * 366,
    "max": None,
}


def _ha_history_normalize(value) -> str:
    return str(value or "").strip().upper()


def _ha_history_find_portfolio_instrument(source_positions, *, ticker: str, market: str = "") -> dict:
    requested_ticker = _ha_history_normalize(ticker)
    requested_market = _ha_history_normalize(market)

    for item in list(source_positions or []):
        if not isinstance(item, dict):
            continue
        item_market = _ha_history_normalize(item.get("market"))
        if requested_market and item_market != requested_market:
            continue

        aliases = {
            _ha_history_normalize(item.get("ticker")),
            _ha_history_normalize(item.get("ticker_full")),
        }
        aliases.discard("")
        if requested_ticker not in aliases:
            continue

        canonical_ticker = _ha_history_normalize(item.get("ticker")) or requested_ticker
        display_ticker = _ha_history_normalize(item.get("ticker_full")) or canonical_ticker
        return {
            "ticker": canonical_ticker,
            "display_ticker": display_ticker,
            "market": item_market or requested_market,
            "name": str(item.get("name") or display_ticker or canonical_ticker),
            "currency": str(item.get("currency") or "").strip().upper(),
        }

    from fastapi import HTTPException
    raise HTTPException(
        status_code=404,
        detail="Instrument is not available in the shared Home Assistant portfolio.",
    )



def _ha_favorite_watchlist_items(api: BackendAPI, source_user_id: int) -> list[dict]:
    """Return only enabled Watchlist items assigned to the HA favorites group."""
    items = list(
        api.watchlist_items(enabled_only=True, user_id=int(source_user_id)) or []
    )
    return [
        item
        for item in items
        if isinstance(item, dict)
        and str(item.get("group_name") or "").strip().casefold() == "ulubione"
    ]

def _ha_history_find_watchlist_instrument(source_items, *, ticker: str, market: str = "") -> dict:
    requested_ticker = _ha_history_normalize(ticker)
    requested_market = _ha_history_normalize(market)

    for item in list(source_items or []):
        if not isinstance(item, dict):
            continue
        item_market = _ha_history_normalize(item.get("market"))
        if requested_market and item_market != requested_market:
            continue
        item_ticker = _ha_history_normalize(item.get("ticker"))
        aliases = {item_ticker}
        if item_market == "GPW" and item_ticker and not item_ticker.endswith(".PL"):
            aliases.add(f"{item_ticker}.PL")
        if item_market == "USA" and item_ticker and not item_ticker.endswith(".US"):
            aliases.add(f"{item_ticker}.US")
        aliases.discard("")
        if requested_ticker not in aliases:
            continue

        canonical_ticker = item_ticker or requested_ticker
        display_ticker = canonical_ticker
        if item_market == "GPW" and canonical_ticker and not canonical_ticker.endswith(".PL"):
            display_ticker = f"{canonical_ticker}.PL"
        elif item_market == "USA" and canonical_ticker and not canonical_ticker.endswith(".US"):
            display_ticker = f"{canonical_ticker}.US"
        return {
            "ticker": canonical_ticker,
            "display_ticker": display_ticker,
            "market": item_market or requested_market,
            "name": str(item.get("name") or display_ticker or canonical_ticker),
            "currency": str(item.get("currency") or "").strip().upper(),
        }

    raise HTTPException(
        status_code=404,
        detail="Instrument is not available in the shared Home Assistant portfolio or watchlist.",
    )


def _ha_history_read_local(connection, *, market: str, ticker: str, period: str) -> dict:
    from datetime import date, timedelta

    selected_period = str(period or "1y").strip().lower()
    if selected_period not in _HA_HISTORY_PERIOD_DAYS:
        from fastapi import HTTPException
        raise HTTPException(
            status_code=422,
            detail="period must be one of: 1w, 1m, 3m, 6m, 1y, 3y, 5y, max",
        )

    table_exists = connection.execute(
        "SELECT 1 FROM sqlite_master "
        "WHERE type='table' AND name='instrument_price_history' LIMIT 1"
    ).fetchone()
    if table_exists is None:
        return {
            "period": selected_period,
            "source": "LOCAL_INSTRUMENT_PRICE_HISTORY",
            "count_total": 0,
            "count": 0,
            "items": [],
        }

    normalized_market = str(market or "").strip().upper()
    normalized_ticker = str(ticker or "").strip().upper()

    rows = connection.execute(
        """
        SELECT price_date, close_price
        FROM instrument_price_history
        WHERE market=? AND ticker=?
        ORDER BY price_date ASC
        """,
        (normalized_market, normalized_ticker),
    ).fetchall()

    parsed = []
    for row in rows:
        raw_date = str(row[0] or "").strip()
        try:
            close = float(row[1])
        except (TypeError, ValueError):
            continue
        if not raw_date or close <= 0:
            continue
        try:
            day = date.fromisoformat(raw_date[:10])
        except ValueError:
            continue
        parsed.append((day, {"date": day.isoformat(), "close": close}))

    if not parsed:
        return {
            "period": selected_period,
            "source": "LOCAL_INSTRUMENT_PRICE_HISTORY",
            "count_total": 0,
            "count": 0,
            "items": [],
        }

    total = len(parsed)
    days = _HA_HISTORY_PERIOD_DAYS[selected_period]
    if days is not None:
        latest_day = parsed[-1][0]
        cutoff = latest_day - timedelta(days=days)
        parsed = [entry for entry in parsed if entry[0] >= cutoff]

    items = [entry[1] for entry in parsed]

    # Keep the response comfortably small for Lovelace/browser_mod.
    # Dashboard ranges up to 5 years must keep every daily point; only the
    # older part of a MAX history may be sampled.
    max_points = 2000
    if len(items) > max_points:
        latest_day = parsed[-1][0]
        recent_cutoff = latest_day - timedelta(days=5 * 366)
        recent_items = [
            entry[1] for entry in parsed if entry[0] >= recent_cutoff
        ]
        older_items = [
            entry[1] for entry in parsed if entry[0] < recent_cutoff
        ]

        if len(recent_items) >= max_points:
            items = recent_items[-max_points:]
        else:
            older_budget = max_points - len(recent_items)
            if len(older_items) <= older_budget:
                sampled_older = older_items
            elif older_budget <= 1:
                sampled_older = older_items[:older_budget]
            else:
                last_old_index = len(older_items) - 1
                sampled_indexes = [
                    round(i * last_old_index / (older_budget - 1))
                    for i in range(older_budget)
                ]
                sampled_older = [older_items[index] for index in sampled_indexes]
            items = sampled_older + recent_items

    return {
        "period": selected_period,
        "source": "LOCAL_INSTRUMENT_PRICE_HISTORY",
        "count_total": total,
        "count": len(items),
        "items": items,
    }


@router.get(
    "/history/{ticker}",
    summary="Pobierz lokalną historię kursu instrumentu dla Home Assistant",
    description=(
        "Zwraca wyłącznie lokalną dzienną historię ceny instrumentu należącego "
        "do portfela lub aktywnej Watchlisty udostępnionej czytnikowi Home Assistant. Endpoint jest "
        "READONLY i nie uruchamia synchronizacji danych rynkowych."
    ),
)
def home_assistant_price_history(
    ticker: str,
    identity: Annotated[CurrentIdentity, Depends(home_assistant_reader)],
    api: Annotated[BackendAPI, Depends(get_backend_api)],
    market: str = "",
    period: str = "1y",
) -> dict:
    reader_user_id = int(identity.user["id"])
    source_user_id = api.home_assistant_source_user_id(reader_user_id)
    portfolio = api.portfolio_summary(user_id=int(source_user_id))
    try:
        instrument = _ha_history_find_portfolio_instrument(
            list(portfolio.get("positions") or []),
            ticker=ticker,
            market=market,
        )
    except HTTPException as exc:
        if exc.status_code != 404:
            raise
        instrument = _ha_history_find_watchlist_instrument(
            _ha_favorite_watchlist_items(api, int(source_user_id)),
            ticker=ticker,
            market=market,
        )

    connection = getattr(api, "connection", None)
    if connection is None:
        raise HTTPException(status_code=503, detail="Database connection unavailable.")

    history = _ha_history_read_local(
        connection,
        market=instrument["market"],
        ticker=instrument["ticker"],
        period=period,
    )
    return {
        "status": "ok",
        "service": "inwestor-home-assistant",
        "foundation": "HA7e",
        "read_only": True,
        "reader_user_id": reader_user_id,
        "source_user_id": int(source_user_id),
        "market": instrument["market"],
        "ticker": instrument["display_ticker"],
        "name": instrument["name"],
        "currency": instrument["currency"],
        **history,
    }


@router.get("/system-alert-events",response_model=dict,summary="Pobierz trwałe zdarzenia zmian stanu systemu dla Home Assistant",description="Zwraca trwały, zdeduplikowany feed zmian kanonicznego stanu systemu wyliczonego przez Inwestora. Pierwsza obserwacja stanowi cichy baseline; parametr after_id umożliwia Home Assistantowi trwałe przesuwanie kursora bez ponownego wysyłania tych samych zdarzeń.",operation_id="home_assistant.system_alert_events")
def home_assistant_system_alert_events(identity: Annotated[CurrentIdentity, Depends(home_assistant_reader)],api: Annotated[BackendAPI, Depends(get_backend_api)],after_id:int=0,limit:int=100)->dict:
    reader=int(identity.user["id"]); source=api.home_assistant_source_user_id(reader)
    if source is None: raise HTTPException(status_code=status.HTTP_403_FORBIDDEN,detail="Brak aktywnego grantu danych dla Home Assistant.")
    after=max(0,int(after_id)); events=list(api.system_alert_events_after_id(user_id=int(source),after_id=after,limit=max(1,min(int(limit),500))) or []); events.sort(key=lambda x:int(x.get("id") or 0)); latest=max([after]+[int(x.get("id") or 0) for x in events])
    return {"status":"ok","service":"inwestor-home-assistant","foundation":"HA10d.3","read_only":True,"reader_user_id":reader,"source_user_id":int(source),"after_id":after,"count":len(events),"latest_event_id":latest,"events":events}
