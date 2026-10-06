from __future__ import annotations

import sqlite3
from typing import Any

from app.backend.share_count import shares_from_statement, shares_pair


# RC1.7.0h.1 is deliberately a foundation layer: it inventories the data
# needed by later Piotroski / Altman / Beneish engines, but does not invent
# missing values and does not calculate scores yet.
MODEL_REQUIREMENTS: dict[str, dict[str, tuple[str, ...]]] = {
    "PIOTROSKI": {
        "current": (
            "net_income",
            "operating_cash_flow",
            "total_assets",
            "total_debt",
            "current_assets",
            "current_liabilities",
            "revenue",
            "gross_profit",
        ),
        "previous": (
            "net_income",
            "total_assets",
            "total_debt",
            "current_assets",
            "current_liabilities",
            "revenue",
            "gross_profit",
        ),
        "external": (),
    },
    "ALTMAN": {
        "current": (
            "current_assets",
            "current_liabilities",
            "total_assets",
            "total_liabilities",
            "ebit",
            "revenue",
            "retained_earnings",
        ),
        "previous": (),
        "external": ("market_cap",),
    },
    "BENEISH": {
        "current": (
            "revenue",
            "accounts_receivable",
            "gross_profit",
            "current_assets",
            "total_assets",
            "depreciation",
            "sga_expense",
            "total_debt",
            "net_income",
            "operating_cash_flow",
        ),
        "previous": (
            "revenue",
            "accounts_receivable",
            "gross_profit",
            "current_assets",
            "total_assets",
            "depreciation",
            "sga_expense",
            "total_debt",
        ),
        "external": (),
    },
}


def _table_exists(connection: sqlite3.Connection, table: str) -> bool:
    row = connection.execute(
        "SELECT 1 FROM sqlite_master WHERE type='table' AND name=?",
        (table,),
    ).fetchone()
    return row is not None


def _row_dict(cursor: sqlite3.Cursor, row: sqlite3.Row | tuple[Any, ...]) -> dict[str, Any]:
    if isinstance(row, sqlite3.Row):
        return dict(row)
    return dict(zip((column[0] for column in cursor.description), row))


def _annual_rows(
    connection: sqlite3.Connection,
    *,
    market: str,
    ticker: str,
    limit: int = 8,
) -> list[dict[str, Any]]:
    if not _table_exists(connection, "financial_statements"):
        raise ValueError("Brak tabeli financial_statements.")

    cursor = connection.execute(
        """
        SELECT *
        FROM financial_statements
        WHERE UPPER(market)=UPPER(?)
          AND UPPER(ticker)=UPPER(?)
          AND period_type='ANNUAL'
        ORDER BY period_end DESC
        LIMIT ?
        """,
        (market, ticker, max(2, min(int(limit), 20))),
    )
    return [_row_dict(cursor, row) for row in cursor.fetchall()]


def _select_previous(
    current: dict[str, Any],
    candidates: list[dict[str, Any]],
) -> dict[str, Any] | None:
    current_year = current.get("fiscal_year")
    if current_year is not None:
        try:
            expected_year = int(current_year) - 1
        except (TypeError, ValueError):
            expected_year = None
        if expected_year is not None:
            for row in candidates:
                try:
                    if int(row.get("fiscal_year")) == expected_year:
                        return row
                except (TypeError, ValueError):
                    continue

    # Historical providers do not always include fiscal_year. In that case the
    # next older ANNUAL statement is the safest deterministic fallback.
    return candidates[0] if candidates else None


def load_statement_pair(
    connection: sqlite3.Connection,
    *,
    market: str,
    ticker: str,
) -> dict[str, Any]:
    market = str(market or "").strip().upper()
    ticker = str(ticker or "").strip().upper()
    if not market or not ticker:
        raise ValueError("market and ticker are required")

    rows = _annual_rows(connection, market=market, ticker=ticker)
    if not rows:
        raise ValueError(f"Brak rocznych sprawozdań dla {market}:{ticker}.")

    current = rows[0]
    previous = _select_previous(current, rows[1:])
    warnings: list[str] = []
    if previous is None:
        warnings.append(
            "Brak poprzedniego raportu rocznego; modele wymagające zmian rok do roku nie będą gotowe."
        )
    elif current.get("fiscal_year") is None or previous.get("fiscal_year") is None:
        warnings.append(
            "Brak pełnych metadanych fiscal_year; poprzedni raport wybrano chronologicznie."
        )

    return {
        "market": market,
        "ticker": ticker,
        "current": current,
        "previous": previous,
        "warnings": warnings,
    }


def _present(statement: dict[str, Any] | None, field: str) -> bool:
    if not statement:
        return False
    value = statement.get(field)
    return value is not None and value != ""


def _external_value(
    connection: sqlite3.Connection,
    *,
    market: str,
    ticker: str,
    field: str,
) -> Any:
    if field == "market_cap":
        if not _table_exists(connection, "fundamentals"):
            return None
        columns = {row[1] for row in connection.execute("PRAGMA table_info(fundamentals)")}
        if "market_cap" not in columns:
            return None
        row = connection.execute(
            """
            SELECT market_cap
            FROM fundamentals
            WHERE UPPER(market)=UPPER(?) AND UPPER(ticker)=UPPER(?)
            ORDER BY updated_at DESC
            LIMIT 1
            """,
            (market, ticker),
        ).fetchone()
        return row[0] if row else None

    if field == "shares_outstanding":
        if not _table_exists(connection, "fundamentals"):
            return None
        columns = {row[1] for row in connection.execute("PRAGMA table_info(fundamentals)")}
        if "shares_outstanding" in columns:
            row = connection.execute(
                """
                SELECT shares_outstanding
                FROM fundamentals
                WHERE UPPER(market)=UPPER(?) AND UPPER(ticker)=UPPER(?)
                ORDER BY updated_at DESC
                LIMIT 1
                """,
                (market, ticker),
            ).fetchone()
            if row and row[0] is not None:
                return row[0]
        return None

    return None


def model_readiness(
    connection: sqlite3.Connection,
    *,
    market: str,
    ticker: str,
    current: dict[str, Any],
    previous: dict[str, Any] | None,
) -> dict[str, Any]:
    result: dict[str, Any] = {}

    for model, requirements in MODEL_REQUIREMENTS.items():
        missing_current = [
            field for field in requirements["current"]
            if not _present(current, field)
        ]
        missing_previous = [
            field for field in requirements["previous"]
            if not _present(previous, field)
        ]
        missing_external = [
            field for field in requirements["external"]
            if _external_value(
                connection,
                market=market,
                ticker=ticker,
                field=field,
            ) is None
        ]

        extra_requirements = 0
        if model == "PIOTROSKI":
            current_shares, previous_shares, _shares_source = shares_pair(
                connection, market=market, ticker=ticker,
                current=current, previous=previous,
            )
            extra_requirements = 2
            if current_shares is None or previous_shares is None:
                if shares_from_statement(current) is None:
                    missing_current.append("shares_outstanding")
                if shares_from_statement(previous) is None:
                    missing_previous.append("shares_outstanding")

        total = (
            len(requirements["current"])
            + len(requirements["previous"])
            + len(requirements["external"])
            + extra_requirements
        )
        missing_count = (
            len(missing_current)
            + len(missing_previous)
            + len(missing_external)
        )
        available = total - missing_count
        coverage_pct = round((available / total * 100.0) if total else 100.0, 1)

        result[model] = {
            "ready": missing_count == 0,
            "coverage_pct": coverage_pct,
            "missing_current": missing_current,
            "missing_previous": missing_previous,
            "missing_external": missing_external,
        }

    return result


def financial_health_context(
    connection: sqlite3.Connection,
    *,
    market: str,
    ticker: str,
) -> dict[str, Any]:
    pair = load_statement_pair(
        connection,
        market=market,
        ticker=ticker,
    )
    current = pair["current"]
    previous = pair["previous"]

    readiness = model_readiness(
        connection,
        market=pair["market"],
        ticker=pair["ticker"],
        current=current,
        previous=previous,
    )

    return {
        "market": pair["market"],
        "ticker": pair["ticker"],
        "currency": str(current.get("currency") or ""),
        "current_period_end": current.get("period_end"),
        "previous_period_end": previous.get("period_end") if previous else None,
        "current_fiscal_year": current.get("fiscal_year"),
        "previous_fiscal_year": previous.get("fiscal_year") if previous else None,
        "current": current,
        "previous": previous,
        "model_readiness": readiness,
        "warnings": pair["warnings"],
    }
