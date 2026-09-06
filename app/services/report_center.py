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
    watchlist_tickers: set[str] | None = None,
) -> dict[str, Any]:
    """Build read-only Report Center data for the authenticated user."""

    today = date.today().isoformat()

    portfolio: set[str] = set()

    if _table_exists(connection, "trades") and _table_exists(connection, "trade_owners"):
        rows = connection.execute(
            """
            SELECT UPPER(TRIM(t.ticker)) AS ticker
            FROM trades t
            JOIN trade_owners o
              ON o.trade_id=t.id
             AND o.user_id=?
            WHERE COALESCE(TRIM(t.ticker),'')<>''
            GROUP BY UPPER(TRIM(t.ticker))
            HAVING SUM(
                CASE
                    WHEN UPPER(COALESCE(t.side,''))='BUY' THEN COALESCE(t.quantity,0)
                    WHEN UPPER(COALESCE(t.side,''))='SELL' THEN -COALESCE(t.quantity,0)
                    ELSE 0
                END
            ) > 0.0000001
            """,
            (int(user_id),),
        ).fetchall()

        portfolio = {
            str(row[0]).strip().upper()
            for row in rows
            if row[0]
        }

    watchlist = {
        str(ticker).strip().upper()
        for ticker in (watchlist_tickers or set())
        if str(ticker or "").strip()
    }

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

    report_tickers = {
        str(item.get("ticker") or "").strip().upper()
        for item in items
        if str(item.get("ticker") or "").strip()
    }

    missing_portfolio = sorted(portfolio - report_tickers)

    for ticker in missing_portfolio:
        company_name = ticker

        if _table_exists(connection, "calendar_events") and _table_exists(connection, "calendar_event_owners"):
            company_row = connection.execute(
                """
                SELECT COALESCE(NULLIF(TRIM(e.company_name),''), e.ticker)
                FROM calendar_events e
                JOIN calendar_event_owners o
                  ON o.calendar_event_id=e.id
                 AND o.user_id=?
                WHERE UPPER(TRIM(e.ticker))=?
                ORDER BY
                    CASE WHEN COALESCE(TRIM(e.company_name),'')<>'' THEN 0 ELSE 1 END,
                    e.event_date DESC,
                    e.id DESC
                LIMIT 1
                """,
                (int(user_id), ticker),
            ).fetchone()

            if company_row and company_row[0]:
                company_name = str(company_row[0]).strip()

        items.append(
            {
                "id": f"missing-report:{ticker}",
                "ticker": ticker,
                "company_name": company_name,
                "event_type": "RAPORT — BRAK TERMINU",
                "event_date": "",
                "status": "BRAK TERMINU",
                "source": "",
                "notes": "Brak terminu raportu w aktualnym kalendarzu.",
                "report_type": "Brak terminu raportu",
                "missing_date": True,
                "in_portfolio": True,
                "in_watchlist": ticker in watchlist,
                "mine": True,
            }
        )

    items.sort(
        key=lambda item: (
            bool(item.get("missing_date")),
            str(item.get("event_date") or "9999-12-31"),
            str(item.get("ticker") or ""),
        )
    )

    return {
        "as_of": today,
        "count": len(items),
        "missing_date_count": sum(bool(item.get("missing_date")) for item in items),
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
