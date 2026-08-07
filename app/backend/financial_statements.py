from __future__ import annotations

import sqlite3
from datetime import datetime, timezone
from typing import Any

_PERIOD_TYPES = {"ANNUAL", "QUARTERLY"}


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _row_dict(row: sqlite3.Row | tuple, columns: list[str] | None = None) -> dict[str, Any]:
    if isinstance(row, sqlite3.Row):
        return dict(row)
    if columns is None:
        raise TypeError("columns are required for tuple rows")
    return dict(zip(columns, row))


def list_financial_statements(
    connection: sqlite3.Connection,
    *,
    market: str = "",
    ticker: str = "",
    period_type: str = "",
    limit: int = 250,
) -> dict[str, Any]:
    market = str(market or "").strip().upper()
    ticker = str(ticker or "").strip().upper()
    period_type = str(period_type or "").strip().upper()
    if period_type and period_type not in _PERIOD_TYPES:
        raise ValueError("period_type must be ANNUAL or QUARTERLY")
    limit = max(1, min(int(limit), 1000))

    clauses: list[str] = []
    params: list[Any] = []
    if market:
        clauses.append("market = ?")
        params.append(market)
    if ticker:
        clauses.append("ticker = ?")
        params.append(ticker)
    if period_type:
        clauses.append("period_type = ?")
        params.append(period_type)

    where = f"WHERE {' AND '.join(clauses)}" if clauses else ""
    cursor = connection.execute(
        f"""
        SELECT id, market, ticker, period_end, period_type,
               fiscal_year, fiscal_quarter, currency,
               revenue, ebitda, ebit, net_income, eps,
               operating_cash_flow, free_cash_flow,
               total_assets, total_liabilities, equity,
               source, reported_at, created_at, updated_at
        FROM financial_statements
        {where}
        ORDER BY period_end DESC, market, ticker
        LIMIT ?
        """,
        (*params, limit),
    )
    columns = [item[0] for item in cursor.description]
    items = [_row_dict(row, columns) for row in cursor.fetchall()]
    return {"total": len(items), "items": items}


def financial_statements_status(connection: sqlite3.Connection) -> dict[str, Any]:
    row = connection.execute(
        """
        SELECT COUNT(*) AS total,
               COUNT(DISTINCT market || ':' || ticker) AS instruments,
               MAX(COALESCE(reported_at, updated_at)) AS latest_report
        FROM financial_statements
        """
    ).fetchone()
    if isinstance(row, sqlite3.Row):
        total, instruments, latest = int(row["total"]), int(row["instruments"]), row["latest_report"]
    else:
        total, instruments, latest = int(row[0]), int(row[1]), row[2]
    by_period = {
        str(r[0] if not isinstance(r, sqlite3.Row) else r["period_type"]): int(r[1] if not isinstance(r, sqlite3.Row) else r["count"])
        for r in connection.execute(
            "SELECT period_type, COUNT(*) AS count FROM financial_statements GROUP BY period_type"
        ).fetchall()
    }
    return {
        "total": total,
        "instruments": instruments,
        "annual_count": int(by_period.get("ANNUAL", 0)),
        "quarterly_count": int(by_period.get("QUARTERLY", 0)),
        "latest_report": latest,
        "provider": "LOCAL_CACHE",
    }


def save_financial_statement(
    connection: sqlite3.Connection,
    *,
    market: str,
    ticker: str,
    period_end: str,
    period_type: str,
    fiscal_year: int | None = None,
    fiscal_quarter: int | None = None,
    currency: str = "",
    revenue: float | None = None,
    ebitda: float | None = None,
    ebit: float | None = None,
    net_income: float | None = None,
    eps: float | None = None,
    operating_cash_flow: float | None = None,
    free_cash_flow: float | None = None,
    total_assets: float | None = None,
    total_liabilities: float | None = None,
    equity: float | None = None,
    source: str = "MANUAL",
    reported_at: str | None = None,
) -> dict[str, Any]:
    market = str(market).strip().upper()
    ticker = str(ticker).strip().upper()
    period_end = str(period_end).strip()
    period_type = str(period_type).strip().upper()
    if not market or not ticker or not period_end:
        raise ValueError("market, ticker and period_end are required")
    if period_type not in _PERIOD_TYPES:
        raise ValueError("period_type must be ANNUAL or QUARTERLY")
    if fiscal_quarter is not None and int(fiscal_quarter) not in (1, 2, 3, 4):
        raise ValueError("fiscal_quarter must be between 1 and 4")

    now = _now()
    connection.execute(
        """
        INSERT INTO financial_statements(
            market, ticker, period_end, period_type, fiscal_year, fiscal_quarter,
            currency, revenue, ebitda, ebit, net_income, eps,
            operating_cash_flow, free_cash_flow, total_assets,
            total_liabilities, equity, source, reported_at, created_at, updated_at
        ) VALUES(
            ?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?
        )
        ON CONFLICT(market, ticker, period_end, period_type) DO UPDATE SET
            fiscal_year=excluded.fiscal_year,
            fiscal_quarter=excluded.fiscal_quarter,
            currency=excluded.currency,
            revenue=excluded.revenue,
            ebitda=excluded.ebitda,
            ebit=excluded.ebit,
            net_income=excluded.net_income,
            eps=excluded.eps,
            operating_cash_flow=excluded.operating_cash_flow,
            free_cash_flow=excluded.free_cash_flow,
            total_assets=excluded.total_assets,
            total_liabilities=excluded.total_liabilities,
            equity=excluded.equity,
            source=excluded.source,
            reported_at=excluded.reported_at,
            updated_at=excluded.updated_at
        """,
        (
            market, ticker, period_end, period_type, fiscal_year, fiscal_quarter,
            str(currency or "").upper(), revenue, ebitda, ebit, net_income, eps,
            operating_cash_flow, free_cash_flow, total_assets, total_liabilities,
            equity, str(source or "MANUAL"), reported_at, now, now,
        ),
    )
    connection.commit()
    row = connection.execute(
        """
        SELECT id, market, ticker, period_end, period_type, fiscal_year,
               fiscal_quarter, currency, revenue, ebitda, ebit, net_income,
               eps, operating_cash_flow, free_cash_flow, total_assets,
               total_liabilities, equity, source, reported_at, created_at, updated_at
        FROM financial_statements
        WHERE market=? AND ticker=? AND period_end=? AND period_type=?
        """,
        (market, ticker, period_end, period_type),
    ).fetchone()
    columns = [d[0] for d in connection.execute("SELECT * FROM financial_statements LIMIT 0").description]
    return _row_dict(row, columns)
