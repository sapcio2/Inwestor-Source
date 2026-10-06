from __future__ import annotations

import sqlite3
from datetime import datetime, timedelta, timezone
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
                retained_earnings, weighted_average_shares_diluted,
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
    retained_earnings: float | None = None,
    weighted_average_shares_diluted: float | None = None,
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
                retained_earnings, weighted_average_shares_diluted,
            source, reported_at, created_at, updated_at
        ) VALUES(
            ?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?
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
                retained_earnings=COALESCE(excluded.retained_earnings, retained_earnings),
                weighted_average_shares_diluted=COALESCE(excluded.weighted_average_shares_diluted, weighted_average_shares_diluted),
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
                retained_earnings, weighted_average_shares_diluted,
            str(source or "MANUAL"), reported_at, now, now,
        ),
    )
    connection.commit()
    cursor = connection.execute(
        """
        SELECT id, market, ticker, period_end, period_type, fiscal_year,
               fiscal_quarter, currency, revenue, ebitda, ebit, net_income,
               eps, operating_cash_flow, free_cash_flow, total_assets,
               total_liabilities, equity, current_assets, current_liabilities,
               total_debt, cash_and_cash_equivalents, pretax_income, tax_expense,
               accounts_receivable, gross_profit, property_plant_equipment,
               depreciation, sga_expense, income_from_continuing_operations,
                retained_earnings, weighted_average_shares_diluted,
               source, reported_at, created_at, updated_at
        FROM financial_statements
        WHERE market=? AND ticker=? AND period_end=? AND period_type=?
        """,
        (market, ticker, period_end, period_type),
    )
    row = cursor.fetchone()
    columns = [d[0] for d in cursor.description]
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
                retained_earnings = report.get("retained_earnings")
                diluted_shares = report.get("weighted_average_shares_diluted")
                if retained_earnings is None and diluted_shares is None:
                    skipped += 1
                    continue
                connection.execute(
                    """
                    UPDATE financial_statements
                    SET retained_earnings=COALESCE(retained_earnings, ?),
                        weighted_average_shares_diluted=COALESCE(weighted_average_shares_diluted, ?),
                        updated_at=?
                    WHERE market=? AND ticker=? AND period_end=? AND period_type=?
                    """,
                    (retained_earnings, diluted_shares, _now(),
                     market, ticker, period_end, period_type),
                )
                connection.commit()
                saved += 1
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
                retained_earnings=report.get("retained_earnings"),
                weighted_average_shares_diluted=report.get("weighted_average_shares_diluted"),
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
    skip_recent_hours: int = 24,
) -> dict[str, Any]:
    """Fill Financial Statements coverage in bounded, resumable batches.

    The batch is selected from enabled Market Intelligence Universe items that
    do not yet have the requested annual history. A successful provider check
    within ``skip_recent_hours`` is treated as a cooldown and is not repeated,
    even when the provider returned no new statements. This prevents a full
    market automation pass from hammering the same instrument repeatedly.

    ``covered_targets`` reflects actual statement coverage. ``completed_targets``
    additionally includes recent successful checks, so callers can show both the
    true coverage counter and deterministic automation progress.
    """
    market = str(market or "").strip().upper()
    if not _table_exists(connection, "market_intelligence_universe"):
        return {
            "market": market,
            "eligible_targets": 0,
            "already_covered": 0,
            "covered_targets": 0,
            "coverage_pct": 0.0,
            "recently_checked": 0,
            "retry_deferred": 0,
            "completed_targets": 0,
            "missing_targets": 0,
            "pending_targets": 0,
            "processed": 0,
            "successful": 0,
            "failed": 0,
            "saved_count": 0,
            "remaining": 0,
            "items": [],
        }

    limit = max(1, min(int(limit or 25), 100))
    min_annual_reports = max(1, min(int(min_annual_reports or 2), 10))
    skip_recent_hours = max(0, min(int(skip_recent_hours or 0), 24 * 30))

    clauses = ["COALESCE(u.enabled,1)=1"]
    params: list[Any] = []
    if market:
        clauses.append("UPPER(u.market)=?")
        params.append(market)

    recent_select = "NULL AS last_ok, NULL AS last_attempt, NULL AS last_status"
    recent_join = ""
    if _table_exists(connection, "financial_statement_sync_history"):
        recent_select = "ok.last_ok AS last_ok, last.last_attempt AS last_attempt, last.last_status AS last_status"
        recent_join = """
        LEFT JOIN (
            SELECT UPPER(market) AS market, UPPER(ticker) AS ticker,
                   MAX(finished_at) AS last_ok
            FROM financial_statement_sync_history
            WHERE status='OK'
            GROUP BY UPPER(market), UPPER(ticker)
        ) ok
          ON ok.market=UPPER(u.market)
         AND ok.ticker=UPPER(u.ticker)
        LEFT JOIN (
            SELECT h1.market, h1.ticker, h1.finished_at AS last_attempt,
                   h1.status AS last_status
            FROM financial_statement_sync_history h1
            JOIN (
                SELECT UPPER(market) AS market, UPPER(ticker) AS ticker,
                       MAX(id) AS max_id
                FROM financial_statement_sync_history
                GROUP BY UPPER(market), UPPER(ticker)
            ) newest ON newest.max_id=h1.id
        ) last
          ON UPPER(last.market)=UPPER(u.market)
         AND UPPER(last.ticker)=UPPER(u.ticker)
        """

    rows = connection.execute(
        f"""
        SELECT
            UPPER(COALESCE(u.market,'')) AS market,
            UPPER(COALESCE(u.ticker,'')) AS ticker,
            COALESCE(u.name,'') AS name,
            COALESCE(u.provider_ticker,'') AS provider_ticker,
            COALESCE(u.currency,'') AS currency,
            COALESCE(fs.annual_count,0) AS annual_count,
            {recent_select}
        FROM market_intelligence_universe u
        LEFT JOIN (
            SELECT UPPER(market) AS market, UPPER(ticker) AS ticker,
                   COUNT(*) AS annual_count
            FROM financial_statements
            WHERE period_type='ANNUAL'
            GROUP BY UPPER(market), UPPER(ticker)
        ) fs
          ON fs.market=UPPER(u.market)
         AND fs.ticker=UPPER(u.ticker)
        {recent_join}
        WHERE {' AND '.join(clauses)}
          AND TRIM(COALESCE(u.market,''))<>''
          AND TRIM(COALESCE(u.ticker,''))<>''
        ORDER BY u.favorite DESC, u.market, u.ticker
        """,
        tuple(params),
    ).fetchall()

    columns = (
        "market", "ticker", "name", "provider_ticker", "currency",
        "annual_count", "last_ok", "last_attempt", "last_status",
    )
    normalized = [
        dict(row) if isinstance(row, sqlite3.Row) else dict(zip(columns, row))
        for row in rows
    ]

    cutoff = datetime.now(timezone.utc) - timedelta(hours=skip_recent_hours)

    def is_recent(value: Any) -> bool:
        if skip_recent_hours <= 0 or not value:
            return False
        try:
            parsed = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
            if parsed.tzinfo is None:
                parsed = parsed.replace(tzinfo=timezone.utc)
            return parsed.astimezone(timezone.utc) >= cutoff
        except (TypeError, ValueError):
            return False

    missing = [
        row for row in normalized
        if int(row.get("annual_count") or 0) < min_annual_reports
    ]
    # RC1.8.0k compatibility: this field describes coverage at the
    # beginning of the batch. New RC1.8.0l counters below describe coverage
    # after processing, so both contracts can coexist without ambiguity.
    already_covered = len(normalized) - len(missing)
    recently_checked_rows = [row for row in missing if is_recent(row.get("last_ok"))]

    error_cutoff = datetime.now(timezone.utc) - timedelta(hours=1)

    def is_recent_error(row: dict[str, Any]) -> bool:
        if str(row.get("last_status") or "").upper() != "ERROR":
            return False
        value = row.get("last_attempt")
        if not value:
            return False
        try:
            parsed = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
            if parsed.tzinfo is None:
                parsed = parsed.replace(tzinfo=timezone.utc)
            return parsed.astimezone(timezone.utc) >= error_cutoff
        except (TypeError, ValueError):
            return False

    retry_deferred_rows = [
        row for row in missing
        if not is_recent(row.get("last_ok")) and is_recent_error(row)
    ]
    pending = [
        row for row in missing
        if not is_recent(row.get("last_ok")) and not is_recent_error(row)
    ]
    batch = pending[:limit]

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

    # Recalculate true coverage after the batch so the UI counter moves
    # immediately (for example USA 312/518).
    covered_after = 0
    if normalized:
        count_clauses = ["COALESCE(u.enabled,1)=1"]
        count_params: list[Any] = []
        if market:
            count_clauses.append("UPPER(u.market)=?")
            count_params.append(market)
        count_params.append(min_annual_reports)
        covered_after = int(connection.execute(
            f"""
            SELECT COUNT(*)
            FROM market_intelligence_universe u
            LEFT JOIN (
                SELECT UPPER(market) AS market, UPPER(ticker) AS ticker,
                       COUNT(*) AS annual_count
                FROM financial_statements
                WHERE period_type='ANNUAL'
                GROUP BY UPPER(market), UPPER(ticker)
            ) fs
              ON fs.market=UPPER(u.market)
             AND fs.ticker=UPPER(u.ticker)
            WHERE {' AND '.join(count_clauses)}
              AND TRIM(COALESCE(u.market,''))<>''
              AND TRIM(COALESCE(u.ticker,''))<>''
              AND COALESCE(fs.annual_count,0) >= ?
            """,
            tuple(count_params),
        ).fetchone()[0] or 0)

    processed = len(items)
    successful = sum(1 for item in items if item["status"] == "OK")
    failed = sum(1 for item in items if item["status"] == "ERROR")
    eligible = len(normalized)
    remaining = max(0, len(pending) - processed)
    completed = max(0, eligible - remaining - len(retry_deferred_rows) - failed)
    coverage_pct = round((covered_after / eligible * 100.0), 1) if eligible else 0.0

    return {
        "market": market,
        "eligible_targets": eligible,
        "already_covered": already_covered,
        "covered_targets": covered_after,
        "coverage_pct": coverage_pct,
        "recently_checked": len(recently_checked_rows),
        "retry_deferred": len(retry_deferred_rows) + failed,
        "completed_targets": completed,
        "missing_targets": max(0, eligible - covered_after),
        "pending_targets": remaining,
        "processed": processed,
        "successful": successful,
        "failed": failed,
        "saved_count": sum(int(item.get("saved_count") or 0) for item in items),
        "remaining": remaining,
        "items": items,
    }



def refresh_financial_statements_incremental(
    connection: sqlite3.Connection,
    *,
    provider: Any,
    lookback_days: int = 21,
    limit: int = 50,
    skip_recent_hours: int = 20,
) -> dict[str, Any]:
    # Refresh statements for companies with a recent confirmed report event.
    # Coverage answers "does the company have enough history?", while this
    # incremental refresh asks "did a new report appear after the latest known
    # statement?". Only confirmed historical calendar events are considered.
    lookback_days = max(1, min(int(lookback_days or 21), 90))
    limit = max(1, min(int(limit or 50), 200))
    skip_recent_hours = max(0, min(int(skip_recent_hours or 0), 24 * 7))

    if not _table_exists(connection, "calendar_events"):
        return {
            "status": "skipped",
            "reason": "calendar_events_missing",
            "eligible_targets": 0,
            "processed": 0,
            "successful": 0,
            "failed": 0,
            "saved_count": 0,
            "items": [],
        }

    if not _table_exists(connection, "market_intelligence_universe"):
        return {
            "status": "skipped",
            "reason": "market_intelligence_universe_missing",
            "eligible_targets": 0,
            "processed": 0,
            "successful": 0,
            "failed": 0,
            "saved_count": 0,
            "items": [],
        }

    calendar_columns = {
        str(row[1]) for row in connection.execute("PRAGMA table_info(calendar_events)")
    }
    required_calendar = {"ticker", "event_date", "event_type"}
    if not required_calendar.issubset(calendar_columns):
        return {
            "status": "skipped",
            "reason": "calendar_events_contract_missing",
            "eligible_targets": 0,
            "processed": 0,
            "successful": 0,
            "failed": 0,
            "saved_count": 0,
            "items": [],
        }

    recent_select = "NULL AS last_ok"
    recent_join = ""
    if _table_exists(connection, "financial_statement_sync_history"):
        recent_select = "sync.last_ok AS last_ok"
        recent_join = r"""
        LEFT JOIN (
            SELECT UPPER(market) AS market,
                   UPPER(ticker) AS ticker,
                   MAX(finished_at) AS last_ok
            FROM financial_statement_sync_history
            WHERE status='OK'
            GROUP BY UPPER(market), UPPER(ticker)
        ) sync
          ON sync.market=UPPER(u.market)
         AND sync.ticker=UPPER(u.ticker)
        """

    rows = connection.execute(
        f"""
        WITH recent_reports AS (
            SELECT
                UPPER(TRIM(ticker)) AS ticker,
                MAX(event_date) AS event_date
            FROM calendar_events
            WHERE COALESCE(TRIM(ticker),'')<>''
              AND COALESCE(TRIM(event_date),'')<>''
              AND UPPER(COALESCE(event_type,'')) LIKE '%RAPORT%'
              AND date(event_date) <= date('now')
              AND date(event_date) >= date('now', ?)
            GROUP BY UPPER(TRIM(ticker))
        )
        SELECT
            UPPER(COALESCE(u.market,'')) AS market,
            UPPER(COALESCE(u.ticker,'')) AS ticker,
            COALESCE(u.name,'') AS name,
            COALESCE(u.provider_ticker,'') AS provider_ticker,
            COALESCE(u.currency,'') AS currency,
            recent_reports.event_date AS event_date,
            {recent_select}
        FROM recent_reports
        JOIN market_intelligence_universe u
          ON UPPER(TRIM(u.ticker))=recent_reports.ticker
         AND COALESCE(u.enabled,1)=1
        {recent_join}
        WHERE TRIM(COALESCE(u.market,''))<>''
          AND TRIM(COALESCE(u.ticker,''))<>''
        ORDER BY
            recent_reports.event_date DESC,
            COALESCE(u.favorite,0) DESC,
            u.market,
            u.ticker
        """,
        (f"-{lookback_days} days",),
    ).fetchall()

    columns = (
        "market", "ticker", "name", "provider_ticker", "currency",
        "event_date", "last_ok",
    )
    normalized = [
        dict(row) if isinstance(row, sqlite3.Row) else dict(zip(columns, row))
        for row in rows
    ]

    cutoff = datetime.now(timezone.utc) - timedelta(hours=skip_recent_hours)

    def is_recent(value: Any) -> bool:
        if skip_recent_hours <= 0 or not value:
            return False
        try:
            parsed = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
            if parsed.tzinfo is None:
                parsed = parsed.replace(tzinfo=timezone.utc)
            return parsed.astimezone(timezone.utc) >= cutoff
        except (TypeError, ValueError):
            return False

    pending = [row for row in normalized if not is_recent(row.get("last_ok"))]
    batch = pending[:limit]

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

    successful = sum(1 for item in items if item.get("status") == "OK")
    failed = sum(1 for item in items if item.get("status") == "ERROR")
    saved_count = sum(int(item.get("saved_count") or 0) for item in items)

    return {
        "status": "ok" if failed == 0 else "partial",
        "lookback_days": lookback_days,
        "eligible_targets": len(normalized),
        "recently_checked": len(normalized) - len(pending),
        "pending_targets": max(0, len(pending) - len(batch)),
        "processed": len(items),
        "successful": successful,
        "failed": failed,
        "saved_count": saved_count,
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
