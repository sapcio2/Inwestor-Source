"""Manual Valuation Snapshot
===========================

Buduje i zapisuje snapshot wyceny na podstawie ręcznie podanej
wartości godziwej z Watchlisty.

Moduł nie uruchamia automatycznego Valuation Engine i nie nadpisuje
źródła MANUAL w tabeli watchlist.
"""

from __future__ import annotations

from datetime import datetime
import json
import sqlite3


def _manual_rating(margin_of_safety_pct: float) -> str:
    if margin_of_safety_pct >= 25:
        return "WYSOKI MARGINES BEZPIECZEŃSTWA"
    if margin_of_safety_pct >= 12:
        return "ATRAKCYJNA WYCENA"
    if margin_of_safety_pct >= 0:
        return "BLISKO WARTOŚCI GODZIWEJ"
    if margin_of_safety_pct >= -15:
        return "LEKKO POWYŻEJ WARTOŚCI"
    return "DROGO WZGLĘDEM MODELU"


def save_manual_valuation_snapshot(
    connection: sqlite3.Connection,
    *,
    ticker: str,
    name: str,
    currency: str,
    fair_value: float | None,
) -> int | None:
    if fair_value is None or fair_value <= 0:
        return None

    normalized_ticker = str(ticker).strip().upper()

    quote = connection.execute(
        """
        SELECT price, COALESCE(currency, '') AS currency
        FROM quotes
        WHERE ticker = ?
        ORDER BY quote_time DESC, rowid DESC
        LIMIT 1
        """,
        (normalized_ticker,),
    ).fetchone()

    if quote is None:
        return None

    current_price = float(quote["price"] or 0.0)
    if current_price <= 0:
        return None

    fair_value = float(fair_value)
    margin = (fair_value - current_price) / fair_value * 100.0
    upside = (fair_value / current_price - 1.0) * 100.0
    confidence = 70
    rating = _manual_rating(margin)
    created_at = datetime.now().isoformat(timespec="seconds")
    snapshot_currency = (
        str(currency).strip().upper()
        or str(quote["currency"] or "").strip().upper()
    )

    valuation_data = {
        "ticker": normalized_ticker,
        "name": str(name).strip() or normalized_ticker,
        "current_price": current_price,
        "currency": snapshot_currency,
        "conservative_value": fair_value,
        "base_value": fair_value,
        "optimistic_value": fair_value,
        "fair_value": fair_value,
        "margin_of_safety_pct": margin,
        "upside_pct": upside,
        "confidence": confidence,
        "rating": rating,
        "methods": [],
        "warnings": [],
        "source": "MANUAL",
        "created_at": created_at,
    }

    cursor = connection.execute(
        """
        INSERT INTO valuation_snapshots(
            created_at,ticker,company_name,current_price,currency,
            conservative_value,base_value,optimistic_value,fair_value,
            margin_of_safety_pct,upside_pct,confidence,rating,valuation_json
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            created_at,
            normalized_ticker,
            valuation_data["name"],
            current_price,
            snapshot_currency,
            fair_value,
            fair_value,
            fair_value,
            fair_value,
            margin,
            upside,
            confidence,
            rating,
            json.dumps(valuation_data, ensure_ascii=False),
        ),
    )

    return int(cursor.lastrowid)


def _table_columns(
    connection: sqlite3.Connection,
    table_name: str,
) -> set[str]:
    """Zwraca nazwy kolumn tabeli albo pusty zbiór."""

    try:
        rows = connection.execute(
            f"PRAGMA table_info({table_name})"
        ).fetchall()
    except sqlite3.DatabaseError:
        return set()

    return {
        str(row["name"] if isinstance(row, sqlite3.Row) else row[1])
        for row in rows
    }


def refresh_manual_valuation_snapshots(
    connection: sqlite3.Connection,
    *,
    tickers: set[str] | None = None,
) -> dict[str, int]:
    """
    Tworzy nowe snapshoty dla aktywnych ręcznych wycen z Watchlisty.

    Gdy ``tickers`` jest podane, przeliczane są wyłącznie spółki,
    których kurs został właśnie poprawnie odświeżony.

    Funkcja zachowuje pełną historię wycen: nie aktualizuje starych
    rekordów, tylko dopisuje nowe snapshoty.
    """

    required_watchlist_columns = {
        "ticker",
        "name",
        "currency",
        "enabled",
        "fair_value",
        "fair_value_source",
    }
    required_quote_columns = {
        "ticker",
        "price",
        "currency",
    }

    if not required_watchlist_columns.issubset(
        _table_columns(connection, "watchlist")
    ):
        return {"eligible": 0, "created": 0, "skipped": 0}

    if not required_quote_columns.issubset(
        _table_columns(connection, "quotes")
    ):
        return {"eligible": 0, "created": 0, "skipped": 0}

    if not _table_columns(connection, "valuation_snapshots"):
        return {"eligible": 0, "created": 0, "skipped": 0}

    normalized_tickers = None
    if tickers is not None:
        normalized_tickers = {
            str(ticker).strip().upper()
            for ticker in tickers
            if str(ticker).strip()
        }

        if not normalized_tickers:
            return {"eligible": 0, "created": 0, "skipped": 0}

    rows = connection.execute(
        """
        SELECT ticker, name, currency, fair_value
        FROM watchlist
        WHERE enabled = 1
          AND fair_value IS NOT NULL
          AND fair_value > 0
          AND UPPER(TRIM(COALESCE(fair_value_source, ''))) = 'MANUAL'
        ORDER BY ticker
        """
    ).fetchall()

    eligible = 0
    created = 0
    skipped = 0

    for row in rows:
        ticker = str(row["ticker"]).strip().upper()

        if (
            normalized_tickers is not None
            and ticker not in normalized_tickers
        ):
            continue

        eligible += 1

        snapshot_id = save_manual_valuation_snapshot(
            connection,
            ticker=ticker,
            name=str(row["name"] or "").strip(),
            currency=str(row["currency"] or "").strip(),
            fair_value=float(row["fair_value"]),
        )

        if snapshot_id is None:
            skipped += 1
        else:
            created += 1

    return {
        "eligible": eligible,
        "created": created,
        "skipped": skipped,
    }

