from __future__ import annotations

import sqlite3
from typing import Any


def _safe_div(numerator: Any, denominator: Any, *, scale: float = 1.0) -> float | None:
    if numerator is None or denominator is None:
        return None
    try:
        numerator = float(numerator)
        denominator = float(denominator)
    except (TypeError, ValueError):
        return None
    if denominator == 0:
        return None
    return numerator / denominator * scale


def _tax_rate(pretax_income: Any, tax_expense: Any) -> float | None:
    rate = _safe_div(tax_expense, pretax_income)
    if rate is None:
        return None
    return min(max(rate, 0.0), 0.50)


def calculate_ratios(statement: dict[str, Any]) -> dict[str, Any]:
    revenue = statement.get("revenue")
    ebitda = statement.get("ebitda")
    ebit = statement.get("ebit")
    net_income = statement.get("net_income")
    free_cash_flow = statement.get("free_cash_flow")
    assets = statement.get("total_assets")
    liabilities = statement.get("total_liabilities")
    equity = statement.get("equity")
    current_assets = statement.get("current_assets")
    current_liabilities = statement.get("current_liabilities")
    total_debt = statement.get("total_debt")
    cash = statement.get("cash_and_cash_equivalents")
    pretax_income = statement.get("pretax_income")
    tax_expense = statement.get("tax_expense")

    tax_rate = _tax_rate(pretax_income, tax_expense)
    nopat = None if ebit is None or tax_rate is None else float(ebit) * (1.0 - tax_rate)

    invested_capital = None
    if total_debt is not None and equity is not None:
        invested_capital = float(total_debt) + float(equity) - float(cash or 0.0)

    return {
        "roe_pct": _safe_div(net_income, equity, scale=100.0),
        "roa_pct": _safe_div(net_income, assets, scale=100.0),
        "roic_pct": _safe_div(nopat, invested_capital, scale=100.0),
        "ebitda_margin_pct": _safe_div(ebitda, revenue, scale=100.0),
        "ebit_margin_pct": _safe_div(ebit, revenue, scale=100.0),
        "net_margin_pct": _safe_div(net_income, revenue, scale=100.0),
        "fcf_margin_pct": _safe_div(free_cash_flow, revenue, scale=100.0),
        "debt_to_equity": _safe_div(total_debt, equity),
        "liabilities_to_equity": _safe_div(liabilities, equity),
        "liabilities_to_assets_pct": _safe_div(liabilities, assets, scale=100.0),
        "current_ratio": _safe_div(current_assets, current_liabilities),
        "asset_turnover": _safe_div(revenue, assets),
        "tax_rate_pct": None if tax_rate is None else tax_rate * 100.0,
        "invested_capital": invested_capital,
        "nopat": nopat,
    }


def _row_dict(cursor: sqlite3.Cursor, row: sqlite3.Row | tuple) -> dict[str, Any]:
    if isinstance(row, sqlite3.Row):
        return dict(row)
    return dict(zip((item[0] for item in cursor.description), row))


def ratios_history(
    connection: sqlite3.Connection,
    *,
    market: str,
    ticker: str,
    period_type: str = "",
    limit: int = 40,
) -> dict[str, Any]:
    market = str(market or "").strip().upper()
    ticker = str(ticker or "").strip().upper()
    period_type = str(period_type or "").strip().upper()
    if not market or not ticker:
        raise ValueError("market and ticker are required")
    if period_type and period_type not in {"ANNUAL", "QUARTERLY"}:
        raise ValueError("period_type must be ANNUAL or QUARTERLY")
    limit = max(1, min(int(limit), 200))

    clauses = ["UPPER(market)=?", "UPPER(ticker)=?"]
    params: list[Any] = [market, ticker]
    if period_type:
        clauses.append("period_type=?")
        params.append(period_type)

    cursor = connection.execute(
        f"""
        SELECT *
        FROM financial_statements
        WHERE {' AND '.join(clauses)}
        ORDER BY period_end DESC
        LIMIT ?
        """,
        (*params, limit),
    )
    items = []
    for row in cursor.fetchall():
        statement = _row_dict(cursor, row)
        items.append(
            {
                "market": statement.get("market"),
                "ticker": statement.get("ticker"),
                "period_end": statement.get("period_end"),
                "period_type": statement.get("period_type"),
                "currency": statement.get("currency") or "",
                "source": statement.get("source") or "",
                **calculate_ratios(statement),
            }
        )
    return {"total": len(items), "items": items}


def latest_ratios(
    connection: sqlite3.Connection,
    *,
    market: str,
    ticker: str,
    period_type: str = "ANNUAL",
) -> dict[str, Any]:
    data = ratios_history(
        connection,
        market=market,
        ticker=ticker,
        period_type=period_type,
        limit=1,
    )
    return {
        "market": str(market or "").upper(),
        "ticker": str(ticker or "").upper(),
        "period_type": str(period_type or "ANNUAL").upper(),
        "item": data["items"][0] if data["items"] else None,
    }


def universe_ratios(
    connection: sqlite3.Connection,
    *,
    period_type: str = "ANNUAL",
) -> dict[str, Any]:
    period_type = str(period_type or "ANNUAL").strip().upper()
    if period_type not in {"ANNUAL", "QUARTERLY"}:
        raise ValueError("period_type must be ANNUAL or QUARTERLY")

    rows = connection.execute(
        """
        SELECT market, ticker
        FROM market_intelligence_universe
        WHERE enabled=1
        ORDER BY market, ticker
        """
    ).fetchall()

    items = []
    for row in rows:
        latest = latest_ratios(
            connection,
            market=row[0],
            ticker=row[1],
            period_type=period_type,
        )
        if latest["item"] is not None:
            items.append(latest["item"])
    return {"total": len(items), "items": items}
