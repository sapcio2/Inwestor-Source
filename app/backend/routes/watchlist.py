from __future__ import annotations

from typing import Annotated, Literal

from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    Query,
)

from app.backend.dependencies import (
    BackendAPI,
    get_backend_api,
)
from app.backend.schemas import (
    WatchlistFiltersResponse,
    WatchlistItemResponse,
    WatchlistResponse,
)


router = APIRouter(
    prefix="/api/v1/watchlist",
    tags=["watchlist"],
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


@router.get(
    "",
    response_model=WatchlistResponse,
    summary="Lista obserwowanych instrumentów",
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

    filtered = [
        item
        for item in items
        if _matches(
            item,
            market=market,
            group=group,
            sector=sector,
            index_name=index_name,
            search=search,
        )
    ]

    return WatchlistResponse(
        total=len(filtered),
        items=filtered,
    )


@router.get(
    "/filters",
    response_model=WatchlistFiltersResponse,
    summary="Wartości filtrów Watchlisty",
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
    summary="Najlepsze okazje z Watchlisty",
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


@router.get(
    "/{market}/{ticker}",
    response_model=WatchlistItemResponse,
    summary="Szczegóły instrumentu z Watchlisty",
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
        **item
    )
