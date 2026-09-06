from __future__ import annotations

from datetime import date
import sqlite3
from typing import Any


def _table_exists(connection: sqlite3.Connection, table: str) -> bool:
    return (
        connection.execute(
            "SELECT 1 FROM sqlite_master WHERE type='table' AND name=? LIMIT 1",
            (table,),
        ).fetchone()
        is not None
    )


def _owned_tickers(
    connection: sqlite3.Connection,
    *,
    user_id: int,
    table: str,
    owner_table: str,
    owner_fk: str,
    enabled_clause: str = "",
) -> set[str]:
    if not _table_exists(connection, table) or not _table_exists(connection, owner_table):
        return set()

    sql = f"""
        SELECT DISTINCT UPPER(TRIM(x.ticker))
        FROM {table} x
        JOIN {owner_table} o ON o.{owner_fk}=x.id
        WHERE o.user_id=?
          AND COALESCE(TRIM(x.ticker),'')<>''
          {enabled_clause}
    """

    try:
        rows = connection.execute(sql, (int(user_id),)).fetchall()
    except sqlite3.Error:
        return set()

    return {
        str(row[0]).strip().upper()
        for row in rows
        if row[0]
    }


def build_report_center(
    connection: sqlite3.Connection,
    *,
    user_id: int,
) -> dict[str, Any]:
    """Build read-only Report Center data for the authenticated user."""

    today = date.today().isoformat()

    portfolio = _owned_tickers(
        connection,
        user_id=user_id,
        table="trades",
        owner_table="trade_owners",
        owner_fk="trade_id",
    )
    watchlist = _owned_tickers(
        connection,
        user_id=user_id,
        table="watchlist",
        owner_table="watchlist_owners",
        owner_fk="watchlist_id",
        enabled_clause="AND COALESCE(x.enabled,1)=1",
    )

    if not _table_exists(connection, "calendar_event_owners"):
        rows = []
    else:
        rows = connection.execute(
            """
            SELECT
                e.id,
                e.ticker,
                e.company_name,
                e.event_type,
                e.event_date,
                e.status,
                e.source,
                e.notes
            FROM calendar_events e
            JOIN calendar_event_owners o
              ON o.calendar_event_id=e.id
             AND o.user_id=?
            WHERE UPPER(COALESCE(e.event_type,'')) LIKE '%RAPORT%'
            ORDER BY e.event_date,e.ticker,e.source,e.id
            """,
            (int(user_id),),
        ).fetchall()

    items: list[dict[str, Any]] = []

    for row in rows:
        item = dict(row)
        ticker = str(item.get("ticker") or "").strip().upper()

        item["ticker"] = ticker
        item["in_portfolio"] = ticker in portfolio
        item["in_watchlist"] = ticker in watchlist
        item["mine"] = bool(
            item["in_portfolio"] or item["in_watchlist"]
        )

        items.append(item)

    return {
        "as_of": today,
        "count": len(items),
        "upcoming_count": sum(
            str(item.get("event_date") or "") >= today
            for item in items
        ),
        "past_count": sum(
            str(item.get("event_date") or "") < today
            for item in items
        ),
        "my_count": sum(
            bool(item.get("mine"))
            for item in items
        ),
        "items": items,
    }
