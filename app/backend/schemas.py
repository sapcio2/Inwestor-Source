from __future__ import annotations

from pydantic import BaseModel, ConfigDict


class HealthResponse(BaseModel):
    """Publiczny kontrakt endpointu zdrowia."""

    model_config = ConfigDict(
        extra="forbid",
    )

    status: str
    service: str
    version: str
    database: str
    schema_version: int
    plugins: int


class PortfolioSummaryResponse(BaseModel):
    """Publiczny kontrakt podsumowania portfela."""

    model_config = ConfigDict(
        extra="forbid",
    )

    position_count: int
    value_pln: float
    gain_pln: float
    positions: list[dict[str, object]]


class WatchlistItemResponse(BaseModel):
    """Publiczny model pozycji Watchlisty 2.0."""

    model_config = ConfigDict(
        extra="forbid",
    )

    id: int
    ticker: str
    name: str
    market: str
    currency: str
    group_name: str
    sector: str
    index_name: str

    current_price: float
    quote_time: str

    buy1: float | None
    buy2: float | None
    buy3: float | None

    fair_value: float | None
    fair_value_source: str
    margin_of_safety_pct: float | None
    upside_pct: float | None
    valuation_confidence: int | None
    valuation_rating: str
    valuation_created_at: str

    dividend_yield: float | None
    next_dividend_ex_date: str
    next_dividend_payment_date: str

    stop_loss: float | None
    take_profit: float | None
    target_weight: float | None

    notes: str
    enabled: bool
    signal: str


class WatchlistResponse(BaseModel):
    """Lista Watchlisty wraz z informacją o filtrach."""

    model_config = ConfigDict(
        extra="forbid",
    )

    total: int
    items: list[WatchlistItemResponse]


class WatchlistFiltersResponse(BaseModel):
    """Dostępne wartości filtrów Watchlisty."""

    model_config = ConfigDict(
        extra="forbid",
    )

    markets: list[str]
    groups: list[str]
    sectors: list[str]
    indexes: list[str]
