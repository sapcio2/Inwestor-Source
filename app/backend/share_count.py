from __future__ import annotations

import sqlite3
from typing import Any

SHARE_COUNT_FIELDS = (
    "shares_outstanding",
    "weighted_average_shares",
    "weighted_average_shares_diluted",
)

def _number(value: Any) -> float | None:
    if value is None or value == "":
        return None
    try:
        return float(value)
    except (TypeError, ValueError):
        return None

def shares_from_statement(statement: dict[str, Any] | None) -> float | None:
    if not statement:
        return None
    for field in SHARE_COUNT_FIELDS:
        value = _number(statement.get(field))
        if value is not None and value > 0:
            return value
    return None

def historical_shares_from_fundamentals(
    connection: sqlite3.Connection, *, market: str, ticker: str
) -> tuple[float | None, float | None]:
    try:
        columns = {row[1] for row in connection.execute("PRAGMA table_info(fundamentals)")}
    except sqlite3.OperationalError:
        return None, None
    if "shares_outstanding" not in columns:
        return None, None
    order_field = "updated_at" if "updated_at" in columns else "rowid"
    try:
        rows = connection.execute(
            f"""
            SELECT shares_outstanding
            FROM fundamentals
            WHERE UPPER(market)=UPPER(?) AND UPPER(ticker)=UPPER(?)
              AND shares_outstanding IS NOT NULL
            ORDER BY {order_field} DESC
            LIMIT 2
            """,
            (market, ticker),
        ).fetchall()
    except sqlite3.OperationalError:
        return None, None
    current = _number(rows[0][0]) if len(rows) >= 1 else None
    previous = _number(rows[1][0]) if len(rows) >= 2 else None
    return current, previous

def shares_pair(
    connection: sqlite3.Connection,
    *,
    market: str,
    ticker: str,
    current: dict[str, Any],
    previous: dict[str, Any] | None,
) -> tuple[float | None, float | None, str]:
    current_shares = shares_from_statement(current)
    previous_shares = shares_from_statement(previous)
    if current_shares is not None and previous_shares is not None:
        return current_shares, previous_shares, "FINANCIAL_STATEMENTS"
    fundamentals_current, fundamentals_previous = historical_shares_from_fundamentals(
        connection, market=market, ticker=ticker
    )
    if fundamentals_current is not None and fundamentals_previous is not None:
        return fundamentals_current, fundamentals_previous, "FUNDAMENTALS_HISTORY"
    return None, None, ""
