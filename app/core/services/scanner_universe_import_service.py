"""Import gotowych grup i Watchlisty do listy Skanera rynku."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable, Protocol

from app.core.instrument_identity import instrument_key
from app.data.watchlist_groups import get_group


class ScannerCompanyLike(Protocol):
    ticker: str
    name: str
    market: str
    currency: str


@dataclass(frozen=True, slots=True)
class ScannerUniverseImportResult:
    source_name: str
    added: int
    existing: int
    total: int


def default_provider_ticker(ticker: str, market: str) -> str:
    """Buduje domyślny ticker dostawcy notowań."""

    normalized_ticker = str(ticker).strip().upper()
    normalized_market = str(market).strip().upper()

    if normalized_market == "GPW":
        return f"{normalized_ticker}.WA"

    if normalized_market == "XETRA":
        return f"{normalized_ticker}.DE"

    return normalized_ticker


def _company_to_row(company: ScannerCompanyLike) -> dict[str, str]:
    ticker = str(company.ticker).strip().upper()
    market = str(company.market).strip().upper()

    return {
        "ticker": ticker,
        "name": str(company.name).strip() or ticker,
        "market": market,
        "currency": str(company.currency).strip().upper(),
        "provider_ticker": default_provider_ticker(ticker, market),
        "enabled": "1",
    }


def _row_identity(row: dict[str, object]) -> str:
    """Zwraca jednoznaczny klucz istniejącego rekordu skanera."""

    return instrument_key(
        row.get("ticker", ""),
        row.get("market", ""),
    )


def _company_identity(company: ScannerCompanyLike) -> str:
    """Zwraca jednoznaczny klucz spółki importowanej."""

    return instrument_key(
        company.ticker,
        company.market,
    )


def merge_companies(
    rows: list[dict[str, str]],
    companies: Iterable[ScannerCompanyLike],
    *,
    source_name: str,
) -> ScannerUniverseImportResult:
    """
    Dodaje wyłącznie brakujące instrumenty ``rynek + ticker``.

    Istniejące rekordy pozostają bez zmian, dzięki czemu importer nie
    nadpisuje ręcznie ustawionych nazw, tickerów dostawcy ani statusu.

    Ten sam ticker może wystąpić równocześnie na różnych rynkach,
    np. ``GPW:BDX`` oraz ``USA:BDX``.
    """

    existing_identities = {
        _row_identity(row)
        for row in rows
        if str(row.get("ticker", "")).strip()
        and str(row.get("market", "")).strip()
    }

    added = 0
    existing = 0

    for company in companies:
        ticker = str(company.ticker).strip()
        market = str(company.market).strip()

        if not ticker or not market:
            continue

        identity = _company_identity(company)

        if identity in existing_identities:
            existing += 1
            continue

        rows.append(_company_to_row(company))
        existing_identities.add(identity)
        added += 1

    return ScannerUniverseImportResult(
        source_name=source_name,
        added=added,
        existing=existing,
        total=len(rows),
    )


def import_group(
    rows: list[dict[str, str]],
    group_name: str,
) -> ScannerUniverseImportResult:
    """Dodaje do listy skanera brakujące spółki z gotowej grupy."""

    definition = get_group(group_name)

    return merge_companies(
        rows,
        definition.companies,
        source_name=definition.name,
    )


def import_watchlist(
    rows: list[dict[str, str]],
    watchlist_items: Iterable[ScannerCompanyLike],
) -> ScannerUniverseImportResult:
    """Dodaje do listy skanera brakujące aktywne pozycje Watchlisty."""

    return merge_companies(
        rows,
        watchlist_items,
        source_name="Aktywna Watchlista",
    )
