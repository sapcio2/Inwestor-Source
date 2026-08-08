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
               current_assets, current_liabilities, total_debt,
               cash_and_cash_equivalents, pretax_income, tax_expense,
               accounts_receivable, gross_profit, property_plant_equipment,
               depreciation, sga_expense, income_from_continuing_operations,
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
    current_assets: float | None = None,
    current_liabilities: float | None = None,
    total_debt: float | None = None,
    cash_and_cash_equivalents: float | None = None,
    pretax_income: float | None = None,
    tax_expense: float | None = None,
    accounts_receivable: float | None = None,
    gross_profit: float | None = None,
    property_plant_equipment: float | None = None,
    depreciation: float | None = None,
    sga_expense: float | None = None,
    income_from_continuing_operations: float | None = None,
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
            total_liabilities, equity, current_assets, current_liabilities,
            total_debt, cash_and_cash_equivalents, pretax_income, tax_expense,
            accounts_receivable, gross_profit, property_plant_equipment,
            depreciation, sga_expense, income_from_continuing_operations,
            source, reported_at, created_at, updated_at
        ) VALUES(
            ?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?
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
            current_assets=excluded.current_assets,
            current_liabilities=excluded.current_liabilities,
            total_debt=excluded.total_debt,
            cash_and_cash_equivalents=excluded.cash_and_cash_equivalents,
            pretax_income=excluded.pretax_income,
            tax_expense=excluded.tax_expense,
            accounts_receivable=excluded.accounts_receivable,
            gross_profit=excluded.gross_profit,
            property_plant_equipment=excluded.property_plant_equipment,
            depreciation=excluded.depreciation,
            sga_expense=excluded.sga_expense,
            income_from_continuing_operations=excluded.income_from_continuing_operations,
            source=excluded.source,
            reported_at=excluded.reported_at,
            updated_at=excluded.updated_at
        """,
        (
            market, ticker, period_end, period_type, fiscal_year, fiscal_quarter,
            str(currency or "").upper(), revenue, ebitda, ebit, net_income, eps,
            operating_cash_flow, free_cash_flow, total_assets, total_liabilities,
            equity, current_assets, current_liabilities, total_debt,
            cash_and_cash_equivalents, pretax_income, tax_expense,
            accounts_receivable, gross_profit, property_plant_equipment,
            depreciation, sga_expense, income_from_continuing_operations,
            str(source or "MANUAL"), reported_at, now, now,
        ),
    )
    connection.commit()
    row = connection.execute(
        """
        SELECT id, market, ticker, period_end, period_type, fiscal_year,
               fiscal_quarter, currency, revenue, ebitda, ebit, net_income,
               eps, operating_cash_flow, free_cash_flow, total_assets,
               total_liabilities, equity, current_assets, current_liabilities,
               total_debt, cash_and_cash_equivalents, pretax_income, tax_expense,
               accounts_receivable, gross_profit, property_plant_equipment,
               depreciation, sga_expense, income_from_continuing_operations,
               source, reported_at, created_at, updated_at
        FROM financial_statements
        WHERE market=? AND ticker=? AND period_end=? AND period_type=?
        """,
        (market, ticker, period_end, period_type),
    ).fetchone()
    columns = [d[0] for d in connection.execute("SELECT * FROM financial_statements LIMIT 0").description]
    return _row_dict(row, columns)



def _table_exists(connection: sqlite3.Connection, table: str) -> bool:
    row = connection.execute(
        "SELECT 1 FROM sqlite_master WHERE type='table' AND name=?",
        (table,),
    ).fetchone()
    return row is not None


def _known_periods(connection: sqlite3.Connection, market: str, ticker: str) -> set[tuple[str, str]]:
    return {
        (str(row[0]), str(row[1]))
        for row in connection.execute(
            """
            SELECT period_end, period_type
            FROM financial_statements
            WHERE market=? AND ticker=?
            """,
            (market, ticker),
        ).fetchall()
    }


def _record_sync(
    connection: sqlite3.Connection,
    *,
    market: str,
    ticker: str,
    provider: str,
    status: str,
    fetched_count: int,
    saved_count: int,
    skipped_count: int,
    error: str = "",
) -> None:
    connection.execute(
        """
        INSERT INTO financial_statement_sync_history(
            market, ticker, provider, status, fetched_count, saved_count,
            skipped_count, error, started_at, finished_at
        ) VALUES(?,?,?,?,?,?,?,?,?,?)
        """,
        (
            market, ticker, provider, status, fetched_count, saved_count,
            skipped_count, error, _now(), _now(),
        ),
    )
    connection.commit()


def financial_statement_sync_history(
    connection: sqlite3.Connection,
    *,
    limit: int = 100,
) -> dict[str, Any]:
    limit = max(1, min(int(limit), 500))
    cursor = connection.execute(
        """
        SELECT id, market, ticker, provider, status, fetched_count,
               saved_count, skipped_count, error, started_at, finished_at
        FROM financial_statement_sync_history
        ORDER BY id DESC
        LIMIT ?
        """,
        (limit,),
    )
    columns = [item[0] for item in cursor.description]
    items = [_row_dict(row, columns) for row in cursor.fetchall()]
    return {"total": len(items), "items": items}


def financial_statement_import_status(connection: sqlite3.Connection) -> dict[str, Any]:
    row = connection.execute(
        """
        SELECT id, market, ticker, provider, status, fetched_count,
               saved_count, skipped_count, error, started_at, finished_at
        FROM financial_statement_sync_history
        ORDER BY id DESC
        LIMIT 1
        """
    ).fetchone()
    if row is None:
        return {
            "last_sync": None,
            "successful_syncs": 0,
            "failed_syncs": 0,
        }
    cursor = connection.execute(
        """
        SELECT
          SUM(CASE WHEN status='OK' THEN 1 ELSE 0 END) AS successful_syncs,
          SUM(CASE WHEN status='ERROR' THEN 1 ELSE 0 END) AS failed_syncs
        FROM financial_statement_sync_history
        """
    )
    counts = cursor.fetchone()
    if isinstance(counts, sqlite3.Row):
        successful = int(counts["successful_syncs"] or 0)
        failed = int(counts["failed_syncs"] or 0)
    else:
        successful = int(counts[0] or 0)
        failed = int(counts[1] or 0)
    cursor = connection.execute(
        """
        SELECT id, market, ticker, provider, status, fetched_count,
               saved_count, skipped_count, error, started_at, finished_at
        FROM financial_statement_sync_history
        ORDER BY id DESC
        LIMIT 1
        """
    )
    columns = [item[0] for item in cursor.description]
    last_sync = _row_dict(cursor.fetchone(), columns)
    return {
        "last_sync": last_sync,
        "successful_syncs": successful,
        "failed_syncs": failed,
    }


def import_financial_statements_for_target(
    connection: sqlite3.Connection,
    *,
    provider: Any,
    market: str,
    ticker: str,
    name: str = "",
    provider_ticker: str = "",
    currency: str = "",
) -> dict[str, Any]:
    from app.backend.financial_statement_provider import FinancialStatementTarget

    market = str(market or "").strip().upper()
    ticker = str(ticker or "").strip().upper()
    if not market or not ticker:
        raise ValueError("market and ticker are required")

    provider_name = str(getattr(provider, "name", provider.__class__.__name__) or "UNKNOWN")
    known = _known_periods(connection, market, ticker)
    target = FinancialStatementTarget(
        market=market,
        ticker=ticker,
        name=str(name or ""),
        provider_ticker=str(provider_ticker or ""),
        currency=str(currency or "").upper(),
    )

    try:
        reports = list(provider.fetch(target, known_periods=known) or [])
        saved = 0
        skipped = 0
        for report in reports:
            period_end = str(report.get("period_end") or "").strip()
            period_type = str(report.get("period_type") or "").strip().upper()
            if not period_end or period_type not in _PERIOD_TYPES:
                skipped += 1
                continue
            key = (period_end, period_type)
            if key in known and not bool(report.get("force_update")):
                skipped += 1
                continue
            save_financial_statement(
                connection,
                market=market,
                ticker=ticker,
                period_end=period_end,
                period_type=period_type,
                fiscal_year=report.get("fiscal_year"),
                fiscal_quarter=report.get("fiscal_quarter"),
                currency=report.get("currency") or currency,
                revenue=report.get("revenue"),
                ebitda=report.get("ebitda"),
                ebit=report.get("ebit"),
                net_income=report.get("net_income"),
                eps=report.get("eps"),
                operating_cash_flow=report.get("operating_cash_flow"),
                free_cash_flow=report.get("free_cash_flow"),
                total_assets=report.get("total_assets"),
                total_liabilities=report.get("total_liabilities"),
                equity=report.get("equity"),
                current_assets=report.get("current_assets"),
                current_liabilities=report.get("current_liabilities"),
                total_debt=report.get("total_debt"),
                cash_and_cash_equivalents=report.get("cash_and_cash_equivalents"),
                pretax_income=report.get("pretax_income"),
                tax_expense=report.get("tax_expense"),
                accounts_receivable=report.get("accounts_receivable"),
                gross_profit=report.get("gross_profit"),
                property_plant_equipment=report.get("property_plant_equipment"),
                depreciation=report.get("depreciation"),
                sga_expense=report.get("sga_expense"),
                income_from_continuing_operations=report.get("income_from_continuing_operations"),
                source=report.get("source") or provider_name,
                reported_at=report.get("reported_at"),
            )
            saved += 1
            known.add(key)
        result = {
            "market": market,
            "ticker": ticker,
            "provider": provider_name,
            "fetched_count": len(reports),
            "saved_count": saved,
            "skipped_count": skipped,
            "status": "OK",
            "error": "",
        }
        _record_sync(connection, **result)
        return result
    except Exception as exc:
        result = {
            "market": market,
            "ticker": ticker,
            "provider": provider_name,
            "fetched_count": 0,
            "saved_count": 0,
            "skipped_count": 0,
            "status": "ERROR",
            "error": str(exc),
        }
        _record_sync(connection, **result)
        return result



def import_financial_statements_coverage(
    connection: sqlite3.Connection,
    *,
    provider: Any,
    market: str = "",
    limit: int = 25,
    min_annual_reports: int = 2,
) -> dict[str, Any]:
    """Fill missing Financial Statements for Composite Rating in safe batches.

    Only enabled Market Intelligence Universe items are considered. Instruments
    that already have at least ``min_annual_reports`` annual statements are
    skipped because they normally have enough history to feed Financial Health,
    Growth and Quality. The function processes at most ``limit`` missing targets
    per call, allowing the web client to iterate in bounded batches.
    """
    if not _table_exists(connection, "market_intelligence_universe"):
        return {
            "market": str(market or "").strip().upper(),
            "eligible_targets": 0,
            "already_covered": 0,
            "missing_targets": 0,
            "processed": 0,
            "successful": 0,
            "failed": 0,
            "saved_count": 0,
            "remaining": 0,
            "items": [],
        }

    market = str(market or "").strip().upper()
    limit = max(1, min(int(limit or 25), 100))
    min_annual_reports = max(1, min(int(min_annual_reports or 2), 10))

    clauses = ["COALESCE(u.enabled,1)=1"]
    params: list[Any] = []
    if market:
        clauses.append("UPPER(u.market)=?")
        params.append(market)

    rows = connection.execute(
        f"""
        SELECT
            UPPER(COALESCE(u.market,'')) AS market,
            UPPER(COALESCE(u.ticker,'')) AS ticker,
            COALESCE(u.name,'') AS name,
            COALESCE(u.provider_ticker,'') AS provider_ticker,
            COALESCE(u.currency,'') AS currency,
            COALESCE(fs.annual_count,0) AS annual_count
        FROM market_intelligence_universe u
        LEFT JOIN (
            SELECT market, ticker, COUNT(*) AS annual_count
            FROM financial_statements
            WHERE period_type='ANNUAL'
            GROUP BY market, ticker
        ) fs
          ON UPPER(fs.market)=UPPER(u.market)
         AND UPPER(fs.ticker)=UPPER(u.ticker)
        WHERE {' AND '.join(clauses)}
          AND TRIM(COALESCE(u.market,''))<>''
          AND TRIM(COALESCE(u.ticker,''))<>''
        ORDER BY
            CASE WHEN COALESCE(fs.annual_count,0) < ? THEN 0 ELSE 1 END,
            u.favorite DESC,
            u.market,
            u.ticker
        """,
        (*params, min_annual_reports),
    ).fetchall()

    columns = (
        "market", "ticker", "name", "provider_ticker", "currency", "annual_count"
    )
    normalized = [
        dict(row) if isinstance(row, sqlite3.Row) else dict(zip(columns, row))
        for row in rows
    ]
    missing = [
        row for row in normalized
        if int(row.get("annual_count") or 0) < min_annual_reports
    ]
    batch = missing[:limit]

    items: list[dict[str, Any]] = []
    for row in batch:
        items.append(
            import_financial_statements_for_target(
                connection,
                provider=provider,
                market=row["market"],
                ticker=row["ticker"],
                name=row["name"],
                provider_ticker=row["provider_ticker"],
                currency=row["currency"],
            )
        )

    processed = len(items)
    return {
        "market": market,
        "eligible_targets": len(normalized),
        "already_covered": len(normalized) - len(missing),
        "missing_targets": len(missing),
        "processed": processed,
        "successful": sum(1 for item in items if item["status"] == "OK"),
        "failed": sum(1 for item in items if item["status"] == "ERROR"),
        "saved_count": sum(int(item.get("saved_count") or 0) for item in items),
        "remaining": max(0, len(missing) - processed),
        "items": items,
    }

def import_financial_statements_universe(
    connection: sqlite3.Connection,
    *,
    provider: Any,
) -> dict[str, Any]:
    if not _table_exists(connection, "market_intelligence_universe"):
        return {"targets": 0, "successful": 0, "failed": 0, "saved_count": 0, "items": []}

    rows = connection.execute(
        """
        SELECT market, ticker,
               COALESCE(name,'') AS name,
               COALESCE(provider_ticker,'') AS provider_ticker,
               COALESCE(currency,'') AS currency
        FROM market_intelligence_universe
        WHERE enabled=1
        ORDER BY market, ticker
        """
    ).fetchall()

    items = []
    for row in rows:
        if isinstance(row, sqlite3.Row):
            data = dict(row)
        else:
            data = dict(zip(("market","ticker","name","provider_ticker","currency"), row))
        items.append(
            import_financial_statements_for_target(
                connection,
                provider=provider,
                **data,
            )
        )

    return {
        "targets": len(items),
        "successful": sum(1 for item in items if item["status"] == "OK"),
        "failed": sum(1 for item in items if item["status"] == "ERROR"),
        "saved_count": sum(int(item["saved_count"]) for item in items),
        "items": items,
    }
