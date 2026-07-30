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
