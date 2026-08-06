from __future__ import annotations

from typing import Annotated, Literal

from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    Query,
)

from app.backend.authorization import authenticated_user, investment_writer
from app.backend.dependencies import (
    BackendAPI,
    get_backend_api,
)
from app.backend.schemas import (
    WatchlistFiltersResponse,
    WatchlistItemResponse,
    WatchlistLevelsUpdateRequest,
    WatchlistResponse,
)


router = APIRouter(
    dependencies=[Depends(authenticated_user)],
    prefix="/api/v1/watchlist",
    tags=["Watchlist"],
)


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


def _enrich(item: dict) -> dict:
    enriched = dict(item)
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
    items = api.watchlist_items(
        enabled_only=(status == "enabled"),
    )

    if status == "disabled":
        items = [
            item
            for item in items
            if not bool(
                item.get("enabled", False)
            )
        ]

    enriched = [_enrich(item) for item in items]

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


@router.get(
    "/filters",
    response_model=WatchlistFiltersResponse,
    summary="Pobierz wartości filtrów Watchlisty",
    description="Zwraca dostępne rynki, grupy, sektory i indeksy.",
    response_description="Dostępne wartości filtrów.",
    operation_id="watchlist.filters",
)
def watchlist_filters(
    api: Annotated[
        BackendAPI,
        Depends(get_backend_api),
    ],
) -> WatchlistFiltersResponse:
    return WatchlistFiltersResponse(
        **api.watchlist_filters()
    )


@router.get(
    "/opportunities",
    response_model=WatchlistResponse,
    summary="Pobierz najlepsze okazje z Watchlisty",
    description="Zwraca najwyżej ocenione okazje według WatchlistService.",
    response_description="Ranking okazji.",
    operation_id="watchlist.opportunities",
)
def watchlist_opportunities(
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
    items = api.watchlist_opportunities(
        limit=limit,
    )
    return WatchlistResponse(
        total=len(items),
        items=items,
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
    market: str,
    ticker: str,
    request: WatchlistLevelsUpdateRequest,
    api: Annotated[BackendAPI, Depends(get_backend_api)],
) -> WatchlistItemResponse:
    try:
        item = api.watchlist_update_levels(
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
    return WatchlistItemResponse(**_enrich(item))


@router.get(
    "/{market}/{ticker}",
    response_model=WatchlistItemResponse,
    summary="Pobierz szczegóły instrumentu",
    description="Zwraca instrument identyfikowany przez parę market i ticker.",
    response_description="Szczegóły instrumentu.",
    operation_id="watchlist.item",
)
def get_watchlist_item(
    market: str,
    ticker: str,
    api: Annotated[
        BackendAPI,
        Depends(get_backend_api),
    ],
) -> WatchlistItemResponse:
    item = api.watchlist_item(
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
        **_enrich(item)
    )
