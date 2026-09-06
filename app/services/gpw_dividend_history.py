from __future__ import annotations

from datetime import date, datetime
from typing import Any, Iterable

from app.services.gpw_dividend_provider import fetch_gpw_dividend_calendar, SOURCE

HISTORY_SOURCE = SOURCE
FIRST_SUPPORTED_YEAR = 1993
BACKFILL_FULL_YEARS = 10


def _normalized_years(years: Iterable[int]) -> list[int]:
    result: list[int] = []
    seen: set[int] = set()
    for raw in years:
        year = int(raw)
        if year < FIRST_SUPPORTED_YEAR or year in seen:
            continue
        seen.add(year)
        result.append(year)
    return sorted(result)


def backfill_years(*, current_year: int | None = None) -> list[int]:
    """Ten full historical calendar years plus the current year.

    For 2026 this is 2016..2026 inclusive.  This is intended for one-time/manual
    backfill and is deliberately separate from the daily maintenance window.
    """
    year = int(current_year or date.today().year)
    return list(range(max(FIRST_SUPPORTED_YEAR, year - BACKFILL_FULL_YEARS), year + 1))


def maintenance_years(*, current_year: int | None = None) -> list[int]:
    """Small FULL Update window: previous year plus current year."""
    year = int(current_year or date.today().year)
    return [y for y in (year - 1, year) if y >= FIRST_SUPPORTED_YEAR]


def sync_gpw_dividend_history(connection, *, years=None, fetcher=None) -> dict[str, Any]:
    """Persist Bankier market history while preserving Bankier date semantics.

    Bankier's ``Dzień dywidendy`` is the last trading day with the right to
    acquire the dividend.  It is stored in the legacy ``ex_date`` column for
    schema compatibility, but consumers must not present BANKIER records as
    exchange ex-dates.

    Default execution is intentionally lightweight and synchronizes only the
    previous + current year.  Use ``years=backfill_years()`` for the one-time
    10-full-years + current-year backfill.
    """
    selected_years = _normalized_years(
        list(years) if years is not None else maintenance_years()
    )
    fetch = fetcher or (
        lambda year: fetch_gpw_dividend_calendar(
            url=f"https://www.bankier.pl/gielda/dywidendy?year={int(year)}"
        )
    )

    seen: set[tuple[str, str, float, str]] = set()
    stored = 0
    errors: list[str] = []
    provider_rows = 0

    for year in selected_years:
        try:
            rows = list(fetch(int(year)))
        except Exception as exc:
            errors.append(f"{year}: {exc}")
            continue

        provider_rows += len(rows)
        for row in rows:
            ticker = str(row.get("ticker") or "").strip().upper()
            event_date = str(row.get("last_buy_with_right") or "").strip()
            amount = row.get("amount_per_share")
            if not ticker or not event_date or amount is None:
                continue

            try:
                amount_value = float(amount)
            except (TypeError, ValueError):
                continue
            if amount_value < 0:
                continue

            payment_date = str(row.get("payment_date") or "").strip()
            key = (ticker, event_date, amount_value, payment_date)
            if key in seen:
                continue
            seen.add(key)

            connection.execute(
                """
                INSERT INTO dividend_history_external(
                    ticker,company_name,ex_date,payment_date,
                    amount_per_share,currency,source,updated_at
                ) VALUES(?,?,?,?,?,?,?,?)
                ON CONFLICT(ticker,ex_date,source) DO UPDATE SET
                    company_name=excluded.company_name,
                    payment_date=excluded.payment_date,
                    amount_per_share=excluded.amount_per_share,
                    currency=excluded.currency,
                    updated_at=excluded.updated_at
                """,
                (
                    ticker,
                    str(row.get("company_name") or ticker),
                    event_date,
                    payment_date,
                    amount_value,
                    str(row.get("currency") or "PLN").upper(),
                    HISTORY_SOURCE,
                    datetime.now().isoformat(timespec="seconds"),
                ),
            )
            stored += 1

    connection.commit()
    return {
        "source": HISTORY_SOURCE,
        "years": selected_years,
        "provider_rows": provider_rows,
        "stored": stored,
        "errors": errors,
        "mode": "maintenance" if selected_years == maintenance_years() else "explicit",
        "date_semantics": (
            "BANKIER: last trading day with right to acquire dividend; "
            "legacy column name ex_date"
        ),
    }
