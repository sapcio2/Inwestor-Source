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
