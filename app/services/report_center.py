from __future__ import annotations

from datetime import date, datetime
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


def _financial_statement_summary(
    connection: sqlite3.Connection,
    *,
    ticker: str,
    event_date: str,
) -> dict[str, Any] | None:
    try:
        event_day = datetime.strptime(str(event_date), "%Y-%m-%d").date()
    except (TypeError, ValueError):
        return None

    year = event_day.year
    month = event_day.month

    if month <= 3:
        expected_period_end = f"{year - 1:04d}-12-31"
    elif month <= 6:
        expected_period_end = f"{year:04d}-03-31"
    elif month <= 9:
        expected_period_end = f"{year:04d}-06-30"
    else:
        expected_period_end = f"{year:04d}-09-30"

    row = connection.execute(
        """
        SELECT
            id,
            market,
            ticker,
            period_end,
            period_type,
            fiscal_year,
            fiscal_quarter,
            currency,
            revenue,
            ebitda,
            ebit,
            net_income,
            eps,
            operating_cash_flow,
            free_cash_flow,
            source,
            reported_at
        FROM financial_statements
        WHERE UPPER(TRIM(ticker)) = ?
          AND period_end = ?
          AND COALESCE(NULLIF(SUBSTR(reported_at, 1, 10), ''), period_end) <= ?
        ORDER BY
            CASE WHEN period_type = 'QUARTERLY' THEN 0 ELSE 1 END,
            id DESC
        LIMIT 1
        """,
        (
            str(ticker or "").strip().upper(),
            expected_period_end,
            str(event_date),
        ),
    ).fetchone()

    if row is None:
        return None

    statement = dict(row)
    statement["comparison"] = _financial_statement_comparison(
        connection,
        statement=statement,
    )
    return statement


def _pct_change(current: Any, previous: Any) -> float | None:
    try:
        current_value = float(current)
        previous_value = float(previous)
    except (TypeError, ValueError):
        return None

    if previous_value == 0:
        return None

    return ((current_value - previous_value) / abs(previous_value)) * 100.0


def _statement_margin(statement: dict[str, Any], field: str) -> float | None:
    try:
        revenue = float(statement.get("revenue"))
        value = float(statement.get(field))
    except (TypeError, ValueError):
        return None

    if revenue == 0:
        return None

    return value / revenue * 100.0


def _quarter_end_offset(period_end: str, offset_quarters: int) -> str | None:
    try:
        current = datetime.strptime(str(period_end), "%Y-%m-%d").date()
    except (TypeError, ValueError):
        return None

    if current.month not in (3, 6, 9, 12):
        return None

    quarter_index = current.year * 4 + ((current.month - 1) // 3)
    target_index = quarter_index + int(offset_quarters)
    target_year, target_quarter_index = divmod(target_index, 4)
    target_month = (target_quarter_index + 1) * 3
    target_day = 31 if target_month in (3, 12) else 30

    return f"{target_year:04d}-{target_month:02d}-{target_day:02d}"


def _financial_statement_for_period(
    connection: sqlite3.Connection,
    *,
    market: str,
    ticker: str,
    period_end: str,
    period_type: str,
) -> dict[str, Any] | None:
    row = connection.execute(
        """
        SELECT
            id,
            market,
            ticker,
            period_end,
            period_type,
            fiscal_year,
            fiscal_quarter,
            currency,
            revenue,
            ebitda,
            ebit,
            net_income,
            eps,
            operating_cash_flow,
            free_cash_flow,
            source,
            reported_at
        FROM financial_statements
        WHERE UPPER(TRIM(market)) = ?
          AND UPPER(TRIM(ticker)) = ?
          AND period_end = ?
          AND period_type = ?
        ORDER BY id DESC
        LIMIT 1
        """,
        (
            str(market or "").strip().upper(),
            str(ticker or "").strip().upper(),
            str(period_end or ""),
            str(period_type or "").strip().upper(),
        ),
    ).fetchone()

    return dict(row) if row is not None else None


def _financial_statement_comparison(
    connection: sqlite3.Connection,
    *,
    statement: dict[str, Any],
) -> dict[str, Any]:
    period_type = str(statement.get("period_type") or "").strip().upper()
    period_end = str(statement.get("period_end") or "")
    market = str(statement.get("market") or "").strip().upper()
    ticker = str(statement.get("ticker") or "").strip().upper()

    previous_period_end: str | None = None
    yoy_period_end: str | None = None

    if period_type == "QUARTERLY":
        previous_period_end = _quarter_end_offset(period_end, -1)
        yoy_period_end = _quarter_end_offset(period_end, -4)
    elif period_type == "ANNUAL":
        yoy_period_end = _quarter_end_offset(period_end, -4)

    previous = (
        _financial_statement_for_period(
            connection,
            market=market,
            ticker=ticker,
            period_end=previous_period_end,
            period_type=period_type,
        )
        if previous_period_end
        else None
    )
    yoy = (
        _financial_statement_for_period(
            connection,
            market=market,
            ticker=ticker,
            period_end=yoy_period_end,
            period_type=period_type,
        )
        if yoy_period_end
        else None
    )

    metrics: dict[str, dict[str, float | None]] = {}
    for field in (
        "revenue",
        "ebitda",
        "ebit",
        "net_income",
        "eps",
        "free_cash_flow",
    ):
        metrics[field] = {
            "qoq_pct": _pct_change(
                statement.get(field),
                previous.get(field) if previous else None,
            ),
            "yoy_pct": _pct_change(
                statement.get(field),
                yoy.get(field) if yoy else None,
            ),
        }

    return {
        "previous_period_end": previous.get("period_end") if previous else None,
        "yoy_period_end": yoy.get("period_end") if yoy else None,
        "metrics": metrics,
        "margins": {
            "ebitda_pct": _statement_margin(statement, "ebitda"),
            "ebit_pct": _statement_margin(statement, "ebit"),
            "net_income_pct": _statement_margin(statement, "net_income"),
        },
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
        item["financial_statement"] = None
        if str(item.get("event_date") or "") < today:
            item["financial_statement"] = _financial_statement_summary(
                connection, ticker=ticker, event_date=str(item.get("event_date") or "")
            )
        item["has_financial_statement"] = bool(item["financial_statement"])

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
                "financial_statement": None,
                "has_financial_statement": False,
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
        "results_available_count": sum(bool(item.get("has_financial_statement")) for item in items),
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
