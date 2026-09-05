from __future__ import annotations

from typing import Annotated, Literal

from fastapi import (
    APIRouter,
    Body,
    Depends,
    HTTPException,
    Query,
)

from app.backend.authorization import authenticated_user, investment_writer
from app.backend.authorization import CurrentIdentity, get_current_identity
from app.backend.dependencies import (
    BackendAPI,
    get_backend_api,
)
from app.data.watchlist_groups import get_group_names
from app.backend.watchlist_user_groups import (
    assign_item_group as _ha7m_assign_item_group,
    create_group as _ha7m_create_group,
    delete_group as _ha7m_delete_group,
    list_groups as _ha7m_list_groups,
    rename_group as _ha7m_rename_group,
)
from app.backend.schemas import (
    WatchlistFiltersResponse,
    WatchlistItemResponse,
    WatchlistCreateRequest,
    WatchlistLevelsUpdateRequest,
    WatchlistResponse,
)


router = APIRouter(
    dependencies=[Depends(authenticated_user)],
    prefix="/api/v1/watchlist",
    tags=["Watchlist"],
)

def _fundamentals_sector_map(api: BackendAPI) -> dict[tuple[str, str], str]:
    # Latest non-empty fundamentals sector keyed by (market, ticker).
    connection = getattr(api, "connection", None)
    if connection is None:
        return {}
    try:
        exists = connection.execute(
            "SELECT 1 FROM sqlite_master WHERE type='table' AND name='fundamentals'"
        ).fetchone()
        if not exists:
            return {}
        rows = connection.execute(
            "SELECT market,ticker,COALESCE(sector,'') AS sector,updated_at "
            "FROM fundamentals "
            "WHERE TRIM(COALESCE(sector,''))<>'' "
            "ORDER BY UPPER(market),UPPER(ticker),updated_at DESC"
        ).fetchall()
    except Exception:
        return {}

    result = {}
    for row in rows:
        try:
            market = str(row["market"] or "").strip().upper()
            ticker = str(row["ticker"] or "").strip().upper()
            sector = str(row["sector"] or "").strip()
        except (TypeError, KeyError, IndexError):
            market = str(row[0] or "").strip().upper()
            ticker = str(row[1] or "").strip().upper()
            sector = str(row[2] or "").strip()
        key = (market, ticker)
        if market and ticker and sector and key not in result:
            result[key] = sector
    return result


def _sector_fallback(item: dict, sector_map: dict[tuple[str, str], str]) -> str:
    current = str(item.get("sector") or "").strip()
    if current:
        return current
    key = (
        str(item.get("market") or "").strip().upper(),
        str(item.get("ticker") or "").strip().upper(),
    )
    return str(sector_map.get(key) or "").strip()




def _matches(
    item: dict,
    *,
    market: str | None,
    group: str | None,
    sector: str | None,
    index_name: str | None,
    search: str | None,
) -> bool:
    comparisons = (
        ("market", market),
        ("group_name", group),
        ("sector", sector),
        ("index_name", index_name),
    )

    for key, selected in comparisons:
        if selected is None:
            continue

        if (
            str(item.get(key, "")).strip().casefold()
            != selected.strip().casefold()
        ):
            return False

    if search:
        needle = search.strip().casefold()
        haystack = " ".join(
            str(item.get(key, ""))
            for key in (
                "ticker",
                "name",
                "market",
                "group_name",
                "sector",
                "index_name",
                "signal",
                "notes",
            )
        ).casefold()

        if needle not in haystack:
            return False

    return True


def _enrich(
    item: dict,
    sector_map: dict[tuple[str, str], str] | None = None,
) -> dict:
    enriched = dict(item)
    if sector_map:
        enriched["sector"] = _sector_fallback(enriched, sector_map)
    enabled = bool(enriched.get("enabled", False))
    price = enriched.get("current_price")
    quote_time = str(enriched.get("quote_time", "")).strip()
    enriched.setdefault("change_pct", None)
    enriched["monitoring_status"] = "AKTYWNY" if enabled else "WYŁĄCZONY"
    enriched["quote_status"] = (
        "AKTUALNE"
        if quote_time and price not in (None, "", 0, 0.0)
        else "BRAK NOTOWANIA"
    )
    return enriched


def _call_user_scoped(api, method_name: str, identity: CurrentIdentity, **kwargs):
    method = getattr(api, method_name)
    try:
        return method(user_id=int(identity.user["id"]), **kwargs)
    except TypeError as exc:
        if "user_id" not in str(exc):
            raise
        return method(**kwargs)


def _sort_items(items: list[dict], *, sort_by: str, order: str) -> list[dict]:
    text_fields = {
        "ticker", "name", "market", "group_name", "sector", "index_name",
        "signal", "monitoring_status", "quote_status",
    }

    def key(item: dict):
        value = item.get(sort_by)
        if sort_by in text_fields:
            return (value is None, str(value or "").casefold())
        try:
            return (value is None, float(value))
        except (TypeError, ValueError):
            return (True, 0.0)

    return sorted(items, key=key, reverse=(order == "desc"))


@router.get(
    "",
    response_model=WatchlistResponse,
    summary="Pobierz obserwowane instrumenty",
    description="Zwraca Watchlistę 2.0 z filtrami rynku, grupy, sektora, indeksu, statusu i wyszukiwania.",
    response_description="Przefiltrowana lista instrumentów.",
    operation_id="watchlist.list",
)
def list_watchlist(
    identity: Annotated[CurrentIdentity, Depends(get_current_identity)],
    api: Annotated[
        BackendAPI,
        Depends(get_backend_api),
    ],
    market: str | None = None,
    group: str | None = None,
    sector: str | None = None,
    index_name: str | None = Query(
        default=None,
        alias="index",
    ),
    status: Literal[
        "all",
        "enabled",
        "disabled",
    ] = "enabled",
    search: str | None = None,
    sort_by: Literal[
        "ticker", "name", "market", "group_name", "sector", "index_name",
        "current_price", "change_pct", "fair_value", "margin_of_safety_pct",
        "dividend_yield", "signal", "monitoring_status", "quote_status",
    ] = "ticker",
    order: Literal["asc", "desc"] = "asc",
) -> WatchlistResponse:
    items = _call_user_scoped(
        api, "watchlist_items", identity,
        enabled_only=(status != "disabled"),
    )

    if status == "disabled":
        items = [
            item
            for item in items
            if not bool(
                item.get("enabled", False)
            )
        ]

    sector_map = _fundamentals_sector_map(api)
    enriched = [_enrich(item, sector_map) for item in items]

    filtered = [
        item
        for item in enriched
        if _matches(
            item,
            market=market,
            group=group,
            sector=sector,
            index_name=index_name,
            search=search,
        )
    ]

    ordered = _sort_items(filtered, sort_by=sort_by, order=order)

    return WatchlistResponse(
        total=len(ordered),
        items=ordered,
    )


@router.post(
    "",
    response_model=WatchlistItemResponse,
    summary="Dodaj pojedynczy instrument do Watchlisty",
    description=(
        "Dodaje instrument do Watchlisty bieżącego użytkownika. "
        "Operacja jest idempotentna i nie modyfikuje prywatnych ustawień innych użytkowników."
    ),
    response_description="Dodany instrument Watchlisty.",
    operation_id="watchlist.add_item",
    dependencies=[Depends(investment_writer)],
)
def add_watchlist_item(
    identity: Annotated[CurrentIdentity, Depends(get_current_identity)],
    request: WatchlistCreateRequest,
    api: Annotated[BackendAPI, Depends(get_backend_api)],
) -> WatchlistItemResponse:
    try:
        item = _call_user_scoped(
            api, "watchlist_add_item", identity,
            ticker=request.ticker,
            market=request.market,
            name=request.name,
            currency=request.currency,
        )
    except ValueError as error:
        raise HTTPException(status_code=422, detail=str(error)) from error

    if item is None:
        raise HTTPException(status_code=500, detail="Nie udało się dodać instrumentu do Watchlisty.")

    return WatchlistItemResponse(
        **_enrich(item, _fundamentals_sector_map(api))
    )


@router.get(
    "/filters",
    response_model=WatchlistFiltersResponse,
    summary="Pobierz wartości filtrów Watchlisty",
    description="Zwraca dostępne rynki, grupy, sektory i indeksy.",
    response_description="Dostępne wartości filtrów.",
    operation_id="watchlist.filters",
)
def watchlist_filters(
    identity: Annotated[CurrentIdentity, Depends(get_current_identity)],
    api: Annotated[
        BackendAPI,
        Depends(get_backend_api),
    ],
) -> WatchlistFiltersResponse:
    values = dict(_call_user_scoped(api, "watchlist_filters", identity))
    sectors = {
        str(value).strip()
        for value in values.get("sectors", [])
        if str(value).strip()
    }
    sectors.update(_fundamentals_sector_map(api).values())
    values["sectors"] = sorted(sectors, key=str.casefold)
    return WatchlistFiltersResponse(**values)


@router.get(
    "/groups",
    summary="Pobierz grupy Watchlisty",
    description="Zwraca gotowe grupy dostępne do importu do Watchlisty bieżącego użytkownika.",
    operation_id="watchlist.groups",
)
def watchlist_groups() -> dict:
    return {"groups": list(get_group_names())}


@router.post(
    "/groups/{group_name}/import",
    dependencies=[Depends(investment_writer)],
    summary="Importuj grupę do Watchlisty użytkownika",
    description="Dodaje instrumenty wybranej gotowej grupy wyłącznie do Watchlisty bieżącego użytkownika.",
    operation_id="watchlist.import_group",
)
def import_watchlist_group(
    identity: Annotated[CurrentIdentity, Depends(get_current_identity)],
    group_name: str,
    api: Annotated[BackendAPI, Depends(get_backend_api)],
) -> dict:
    method = getattr(api, "watchlist_import_group", None)
    if method is None:
        raise HTTPException(status_code=501, detail="Backend nie obsługuje importu grup Watchlisty.")
    try:
        return method(user_id=int(identity.user["id"]), group_name=group_name)
    except (ValueError, KeyError) as error:
        raise HTTPException(status_code=422, detail=str(error)) from error



# HA7m BEGIN user watchlist groups

def _ha7m_connection(api: BackendAPI):
    connection = getattr(api, "connection", None)
    if connection is None:
        raise HTTPException(status_code=500, detail="Brak połączenia z bazą Watchlisty.")
    return connection


@router.get(
    "/user-groups",
    summary="Pobierz własne grupy Watchlisty",
    description="Zwraca prywatne grupy Watchlisty bieżącego użytkownika, także puste.",
    operation_id="watchlist.user_groups.list",
)
def list_user_watchlist_groups(
    identity: Annotated[CurrentIdentity, Depends(get_current_identity)],
    api: Annotated[BackendAPI, Depends(get_backend_api)],
) -> dict:
    groups = _ha7m_list_groups(_ha7m_connection(api), int(identity.user["id"]))
    return {"groups": groups}


@router.post(
    "/user-groups",
    status_code=201,
    dependencies=[Depends(investment_writer)],
    summary="Utwórz własną grupę Watchlisty",
    description="Tworzy prywatną, także pustą, grupę Watchlisty bieżącego użytkownika.",
    operation_id="watchlist.user_groups.create",
)
def create_user_watchlist_group(
    identity: Annotated[CurrentIdentity, Depends(get_current_identity)],
    api: Annotated[BackendAPI, Depends(get_backend_api)],
    payload: dict = Body(...),
) -> dict:
    try:
        return _ha7m_create_group(
            _ha7m_connection(api), int(identity.user["id"]), payload.get("name")
        )
    except ValueError as error:
        raise HTTPException(status_code=422, detail=str(error)) from error


@router.patch(
    "/user-groups/{group_name}",
    dependencies=[Depends(investment_writer)],
    summary="Zmień nazwę własnej grupy Watchlisty",
    description="Zmienia nazwę prywatnej grupy i przenosi do nowej nazwy wyłącznie przypisania bieżącego użytkownika.",
    operation_id="watchlist.user_groups.rename",
)
def rename_user_watchlist_group(
    identity: Annotated[CurrentIdentity, Depends(get_current_identity)],
    group_name: str,
    api: Annotated[BackendAPI, Depends(get_backend_api)],
    payload: dict = Body(...),
) -> dict:
    try:
        return _ha7m_rename_group(
            _ha7m_connection(api),
            int(identity.user["id"]),
            group_name,
            payload.get("name"),
        )
    except KeyError as error:
        raise HTTPException(status_code=404, detail=str(error.args[0])) from error
    except ValueError as error:
        raise HTTPException(status_code=422, detail=str(error)) from error


@router.delete(
    "/user-groups/{group_name}",
    dependencies=[Depends(investment_writer)],
    summary="Usuń pustą własną grupę Watchlisty",
    description="Usuwa prywatną grupę bieżącego użytkownika tylko wtedy, gdy nie zawiera żadnych instrumentów.",
    operation_id="watchlist.user_groups.delete",
)
def delete_user_watchlist_group(
    identity: Annotated[CurrentIdentity, Depends(get_current_identity)],
    group_name: str,
    api: Annotated[BackendAPI, Depends(get_backend_api)],
) -> dict:
    try:
        _ha7m_delete_group(_ha7m_connection(api), int(identity.user["id"]), group_name)
    except KeyError as error:
        raise HTTPException(status_code=404, detail=str(error.args[0])) from error
    except ValueError as error:
        raise HTTPException(status_code=409, detail=str(error)) from error
    return {"deleted": True, "name": group_name}


@router.put(
    "/{market}/{ticker}/group",
    dependencies=[Depends(investment_writer)],
    summary="Przypisz instrument do własnej grupy Watchlisty",
    description="Przypisuje instrument bieżącego użytkownika do jego prywatnej grupy albo usuwa przypisanie po podaniu pustej nazwy grupy.",
    operation_id="watchlist.user_groups.assign_item",
)
def assign_user_watchlist_group(
    identity: Annotated[CurrentIdentity, Depends(get_current_identity)],
    market: str,
    ticker: str,
    api: Annotated[BackendAPI, Depends(get_backend_api)],
    payload: dict = Body(...),
) -> dict:
    try:
        assigned = _ha7m_assign_item_group(
            _ha7m_connection(api),
            int(identity.user["id"]),
            market,
            ticker,
            payload.get("group_name", ""),
        )
    except KeyError as error:
        raise HTTPException(status_code=404, detail=str(error.args[0])) from error
    except ValueError as error:
        raise HTTPException(status_code=422, detail=str(error)) from error
    item = _call_user_scoped(
        api, "watchlist_item", identity, market=market, ticker=ticker
    )
    if item is None:
        raise HTTPException(status_code=404, detail=f"Nie znaleziono pozycji {market.upper()}:{ticker.upper()}.")
    enriched = _enrich(item, _fundamentals_sector_map(api))
    enriched["group_name"] = assigned
    return enriched

# HA7m END user watchlist groups


@router.get(
    "/opportunities",
    response_model=WatchlistResponse,
    summary="Pobierz najlepsze okazje z Watchlisty",
    description="Zwraca najwyżej ocenione okazje według WatchlistService.",
    response_description="Ranking okazji.",
    operation_id="watchlist.opportunities",
)
def watchlist_opportunities(
    identity: Annotated[CurrentIdentity, Depends(get_current_identity)],
    api: Annotated[
        BackendAPI,
        Depends(get_backend_api),
    ],
    limit: int = Query(
        default=10,
        ge=1,
        le=100,
    ),
) -> WatchlistResponse:
    items = _call_user_scoped(
        api, "watchlist_opportunities", identity,
        limit=limit,
    )
    sector_map = _fundamentals_sector_map(api)
    enriched = [_enrich(item, sector_map) for item in items]
    return WatchlistResponse(
        total=len(enriched),
        items=enriched,
    )


@router.patch(
    "/{market}/{ticker}/levels",
    response_model=WatchlistItemResponse,
    summary="Zapisz poziomy transakcyjne Watchlisty",
    description=(
        "Aktualizuje poziomy Kup 1/2/3, Stop Loss, Target, Fair Value, "
        "udział docelowy i notatkę wskazanego instrumentu."
    ),
    response_description="Zaktualizowany instrument Watchlisty.",
    operation_id="watchlist.update_levels",
    dependencies=[Depends(investment_writer)],
)
def update_watchlist_levels(
    identity: Annotated[CurrentIdentity, Depends(get_current_identity)],
    market: str,
    ticker: str,
    request: WatchlistLevelsUpdateRequest,
    api: Annotated[BackendAPI, Depends(get_backend_api)],
) -> WatchlistItemResponse:
    try:
        item = _call_user_scoped(
            api, "watchlist_update_levels", identity,
            market=market,
            ticker=ticker,
            values=request.model_dump(exclude_unset=True),
        )
    except ValueError as error:
        raise HTTPException(status_code=422, detail=str(error)) from error

    if item is None:
        raise HTTPException(
            status_code=404,
            detail=f"Nie znaleziono pozycji {market.upper()}:{ticker.upper()}.",
        )
    return WatchlistItemResponse(
        **_enrich(item, _fundamentals_sector_map(api))
    )


@router.get(
    "/{market}/{ticker}",
    response_model=WatchlistItemResponse,
    summary="Pobierz szczegóły instrumentu",
    description="Zwraca instrument identyfikowany przez parę market i ticker.",
    response_description="Szczegóły instrumentu.",
    operation_id="watchlist.item",
)
def get_watchlist_item(
    identity: Annotated[CurrentIdentity, Depends(get_current_identity)],
    market: str,
    ticker: str,
    api: Annotated[
        BackendAPI,
        Depends(get_backend_api),
    ],
) -> WatchlistItemResponse:
    item = _call_user_scoped(
        api, "watchlist_item", identity,
        market=market,
        ticker=ticker,
    )

    if item is None:
        raise HTTPException(
            status_code=404,
            detail=(
                "Nie znaleziono pozycji "
                f"{market.upper()}:{ticker.upper()}."
            ),
        )

    return WatchlistItemResponse(
        **_enrich(item, _fundamentals_sector_map(api))
    )

# WEB_WATCHLIST_CHART_POPUP_FIX2_LOCAL_HISTORY
def _watchlist_popup_history_key(value: str) -> str:
    return str(value or "").strip().upper()


def _watchlist_popup_canonical_ticker(ticker: str, market: str) -> str:
    value = _watchlist_popup_history_key(ticker)
    market_value = _watchlist_popup_history_key(market)
    if market_value == "GPW" and value.endswith(".PL"):
        value = value[:-3]
    elif market_value == "USA" and value.endswith(".US"):
        value = value[:-3]
    return value


def _watchlist_popup_period_days(period: str) -> int | None:
    value = str(period or "6m").strip().lower()
    aliases = {
        "1t": 7, "1w": 7, "1wk": 7, "5d": 7, "7d": 7,
        "1m": 31, "1mo": 31, "1mon": 31,
        "3m": 93, "3mo": 93,
        "6m": 186, "6mo": 186,
        "1r": 366, "1y": 366, "1yr": 366,
        "3r": 1096, "3y": 1096, "3yr": 1096,
        "5r": 1827, "5y": 1827, "5yr": 1827,
        "max": None,
    }
    if value not in aliases:
        raise HTTPException(status_code=422, detail=f"Nieobsługiwany zakres historii: {period}")
    return aliases[value]


def _watchlist_popup_ema(values: list[float], span: int) -> list[float | None]:
    if not values:
        return []
    alpha = 2.0 / (span + 1.0)
    result: list[float | None] = []
    current: float | None = None
    for value in values:
        current = float(value) if current is None else (float(value) * alpha + current * (1.0 - alpha))
        result.append(current)
    return result


def _watchlist_popup_rsi(values: list[float], period: int = 14) -> float | None:
    if len(values) <= period:
        return None
    deltas = [values[index] - values[index - 1] for index in range(1, len(values))]
    gains = [max(delta, 0.0) for delta in deltas[-period:]]
    losses = [max(-delta, 0.0) for delta in deltas[-period:]]
    avg_gain = sum(gains) / period
    avg_loss = sum(losses) / period
    if avg_loss == 0:
        return 100.0 if avg_gain > 0 else 50.0
    rs = avg_gain / avg_loss
    return 100.0 - (100.0 / (1.0 + rs))


@router.get(
    "/price-history/{market}/{ticker}",
    summary="Lokalna historia kursu instrumentu z Watchlisty",
    description=(
        "Zwraca lokalną historię instrument_price_history wyłącznie dla instrumentu "
        "należącego do aktywnej Watchlisty bieżącego użytkownika."
    ),
    operation_id="watchlist.price_history",
)
def watchlist_price_history(
    identity: Annotated[CurrentIdentity, Depends(get_current_identity)],
    market: str,
    ticker: str,
    api: Annotated[BackendAPI, Depends(get_backend_api)],
    period: str = Query(default="6m"),
) -> dict:
    requested_market = _watchlist_popup_history_key(market)
    requested_ticker = _watchlist_popup_canonical_ticker(ticker, requested_market)

    source_items = _call_user_scoped(
        api, "watchlist_items", identity,
        enabled_only=True,
    )
    instrument = None
    for item in source_items:
        item_market = _watchlist_popup_history_key(item.get("market"))
        item_ticker = _watchlist_popup_canonical_ticker(item.get("ticker"), item_market)
        item_full = _watchlist_popup_canonical_ticker(item.get("ticker_full"), item_market)
        if item_market == requested_market and requested_ticker in {item_ticker, item_full}:
            instrument = item
            break

    if instrument is None:
        raise HTTPException(status_code=404, detail=f"Instrument {ticker} nie należy do aktywnej Watchlisty.")

    connection = getattr(api, "connection", None)
    if connection is None:
        raise HTTPException(status_code=500, detail="Brak połączenia z bazą danych.")

    canonical_ticker = _watchlist_popup_canonical_ticker(
        instrument.get("ticker") or requested_ticker,
        requested_market,
    )
    aliases = {canonical_ticker, requested_ticker}
    if requested_market == "GPW":
        aliases.add(f"{canonical_ticker}.PL")
    elif requested_market == "USA":
        aliases.add(f"{canonical_ticker}.US")
    aliases = {alias for alias in aliases if alias}

    placeholders = ",".join("?" for _ in aliases)
    # WEB_WATCHLIST_CHART_POPUP_FIX3_TECHNICAL_ENGINE
    sql = (
        "SELECT market, ticker, provider_ticker, price_date, "
        "open_price, high_price, low_price, close_price, currency, source "
        "FROM instrument_price_history "
        "WHERE UPPER(market) = ? AND UPPER(ticker) IN (" + placeholders + ") "
        "ORDER BY price_date ASC"
    )
    rows = connection.execute(
        sql,
        [requested_market, *sorted(alias.upper() for alias in aliases)],
    ).fetchall()

    if not rows:
        raise HTTPException(
            status_code=404,
            detail=f"Brak lokalnej historii kursu dla {requested_market}:{canonical_ticker}.",
        )

    normalized = []
    for row in rows:
        if hasattr(row, "keys"):
            normalized.append(dict(row))
        else:
            normalized.append({
                "market": row[0], "ticker": row[1], "provider_ticker": row[2],
                "price_date": row[3], "open_price": row[4], "high_price": row[5],
                "low_price": row[6], "close_price": row[7], "currency": row[8],
                "source": row[9],
            })

    days = _watchlist_popup_period_days(period)
    if days is not None:
        from datetime import date, timedelta
        latest = date.fromisoformat(str(normalized[-1]["price_date"])[:10])
        cutoff = latest - timedelta(days=days)
        normalized = [
            row for row in normalized
            if date.fromisoformat(str(row["price_date"])[:10]) >= cutoff
        ]

    closes = [float(row["close_price"]) for row in normalized]
    if not closes:
        raise HTTPException(status_code=404, detail="Brak punktów historii w wybranym zakresie.")

    ema20 = _watchlist_popup_ema(closes, 20)
    ema50 = _watchlist_popup_ema(closes, 50)
    ema200 = _watchlist_popup_ema(closes, 200)
    ema12 = _watchlist_popup_ema(closes, 12)
    ema26 = _watchlist_popup_ema(closes, 26)

    points = []
    for index, row in enumerate(normalized):
        points.append({
            "date": str(row["price_date"])[:10],
            "close": closes[index],
            "ema20": ema20[index],
            "ema50": ema50[index],
            "ema200": ema200[index],
        })

    start_price = closes[0]
    current_price = closes[-1]
    change_pct = ((current_price / start_price) - 1.0) * 100.0 if start_price else 0.0
    rsi = _watchlist_popup_rsi(closes)
    macd = (ema12[-1] - ema26[-1]) if ema12 and ema26 else None

    trend = "BOCZNY"
    if ema20 and ema50:
        if ema20[-1] > ema50[-1] * 1.01:
            trend = "WZROSTOWY"
        elif ema20[-1] < ema50[-1] * 0.99:
            trend = "SPADKOWY"

    atr = None
    supports: list[float] = []
    resistances: list[float] = []
    complete_ohlc = [
        row for row in normalized
        if row.get("high_price") is not None and row.get("low_price") is not None
    ]
    if len(complete_ohlc) >= 12:
        try:
            import pandas as pd
            from app.market.technical import add_indicators, summary as technical_summary

            frame = pd.DataFrame(
                {
                    "Open": [
                        float(row.get("open_price") or row["close_price"])
                        for row in complete_ohlc
                    ],
                    "High": [float(row["high_price"]) for row in complete_ohlc],
                    "Low": [float(row["low_price"]) for row in complete_ohlc],
                    "Close": [float(row["close_price"]) for row in complete_ohlc],
                },
                index=pd.to_datetime(
                    [str(row["price_date"])[:10] for row in complete_ohlc]
                ),
            )
            frame = add_indicators(frame)
            info = technical_summary(frame)
            trend = str(info.get("trend") or trend)
            rsi = float(info["rsi"]) if info.get("rsi") is not None else rsi
            macd = float(info["macd"]) if info.get("macd") is not None else macd
            atr_value = info.get("atr")
            atr = float(atr_value) if atr_value is not None else None
            supports = [
                float(value) for value in (info.get("supports") or [])
                if value is not None
            ]
            resistances = [
                float(value) for value in (info.get("resistances") or [])
                if value is not None
            ]
        except Exception:
            atr = None
            supports = []
            resistances = []

    return {
        "market": requested_market,
        "ticker": canonical_ticker,
        "name": instrument.get("name") or canonical_ticker,
        "currency": normalized[-1].get("currency") or instrument.get("currency") or "",
        "period": str(period or "6m"),
        "source": "LOCAL_INSTRUMENT_PRICE_HISTORY",
        "points": points,
        "statistics": {
            "start_price": start_price,
            "current_price": current_price,
            "change_pct": change_pct,
            "minimum": min(closes),
            "maximum": max(closes),
            "observations": len(closes),
        },
        "technical": {
            "trend": trend,
            "ema20": ema20[-1] if ema20 else None,
            "ema50": ema50[-1] if ema50 else None,
            "ema200": ema200[-1] if ema200 else None,
            "rsi": rsi,
            "macd": macd,
            "atr": atr,
            "supports": supports,
            "resistances": resistances,
        },
    }
# WEB_WATCHLIST_CHART_POPUP_FIX2_LOCAL_HISTORY_END
