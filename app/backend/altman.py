from __future__ import annotations

import sqlite3
from typing import Any

from app.backend.financial_health import load_statement_pair


def _number(value: Any) -> float | None:
    if value is None or value == "":
        return None
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def _safe_div(numerator: Any, denominator: Any) -> float | None:
    numerator = _number(numerator)
    denominator = _number(denominator)
    if numerator is None or denominator is None or denominator == 0:
        return None
    return numerator / denominator


def _table_exists(connection: sqlite3.Connection, table: str) -> bool:
    row = connection.execute(
        "SELECT 1 FROM sqlite_master WHERE type='table' AND name=?",
        (table,),
    ).fetchone()
    return row is not None


def _fundamental_market_cap(
    connection: sqlite3.Connection,
    *,
    market: str,
    ticker: str,
) -> float | None:
    if not _table_exists(connection, "fundamentals"):
        return None

    columns = {row[1] for row in connection.execute("PRAGMA table_info(fundamentals)")}
    if "market_cap" not in columns:
        return None

    order_field = "updated_at" if "updated_at" in columns else "rowid"
    row = connection.execute(
        f"""
        SELECT market_cap
        FROM fundamentals
        WHERE UPPER(market)=UPPER(?) AND UPPER(ticker)=UPPER(?)
          AND market_cap IS NOT NULL
        ORDER BY {order_field} DESC
        LIMIT 1
        """,
        (market, ticker),
    ).fetchone()
    return _number(row[0]) if row else None


def _component(
    *,
    code: str,
    label: str,
    ratio: float | None,
    coefficient: float,
    explanation: str,
    required_fields: list[str],
) -> dict[str, Any]:
    contribution = ratio * coefficient if ratio is not None else None
    return {
        "code": code,
        "label": label,
        "available": ratio is not None,
        "ratio": ratio,
        "coefficient": coefficient,
        "contribution": contribution,
        "explanation": explanation,
        "required_fields": required_fields,
    }


def _zone(z_score: float | None) -> str:
    if z_score is None:
        return "INCOMPLETE"
    if z_score > 2.99:
        return "SAFE"
    if z_score < 1.81:
        return "DISTRESS"
    return "GREY"


def _risk_label(zone: str) -> str:
    return {
        "SAFE": "LOW",
        "GREY": "MEDIUM",
        "DISTRESS": "HIGH",
        "INCOMPLETE": "UNKNOWN",
    }[zone]


def altman_z_score(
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

    total_assets = _number(current.get("total_assets"))
    total_liabilities = _number(current.get("total_liabilities"))
    current_assets = _number(current.get("current_assets"))
    current_liabilities = _number(current.get("current_liabilities"))
    retained_earnings = _number(current.get("retained_earnings"))
    ebit = _number(current.get("ebit"))
    revenue = _number(current.get("revenue"))
    market_cap = _fundamental_market_cap(
        connection,
        market=pair["market"],
        ticker=pair["ticker"],
    )

    working_capital = (
        current_assets - current_liabilities
        if current_assets is not None and current_liabilities is not None
        else None
    )

    x1 = _safe_div(working_capital, total_assets)
    x2 = _safe_div(retained_earnings, total_assets)
    x3 = _safe_div(ebit, total_assets)
    x4 = _safe_div(market_cap, total_liabilities)
    x5 = _safe_div(revenue, total_assets)

    components = [
        _component(
            code="X1_WORKING_CAPITAL_TO_ASSETS",
            label="Working Capital / Total Assets",
            ratio=x1,
            coefficient=1.2,
            explanation=(
                "Miara krótkoterminowej płynności względem aktywów."
                if x1 is not None else
                "Brak current_assets, current_liabilities lub total_assets."
            ),
            required_fields=["current_assets", "current_liabilities", "total_assets"],
        ),
        _component(
            code="X2_RETAINED_EARNINGS_TO_ASSETS",
            label="Retained Earnings / Total Assets",
            ratio=x2,
            coefficient=1.4,
            explanation=(
                "Miara skumulowanej rentowności względem aktywów."
                if x2 is not None else
                "Brak retained_earnings lub total_assets."
            ),
            required_fields=["retained_earnings", "total_assets"],
        ),
        _component(
            code="X3_EBIT_TO_ASSETS",
            label="EBIT / Total Assets",
            ratio=x3,
            coefficient=3.3,
            explanation=(
                "Miara produktywności aktywów przed odsetkami i podatkami."
                if x3 is not None else
                "Brak ebit lub total_assets."
            ),
            required_fields=["ebit", "total_assets"],
        ),
        _component(
            code="X4_MARKET_CAP_TO_LIABILITIES",
            label="Market Value Equity / Total Liabilities",
            ratio=x4,
            coefficient=0.6,
            explanation=(
                "Porównuje wartość rynkową kapitału do zobowiązań."
                if x4 is not None else
                "Brak market_cap lub total_liabilities."
            ),
            required_fields=["market_cap", "total_liabilities"],
        ),
        _component(
            code="X5_SALES_TO_ASSETS",
            label="Revenue / Total Assets",
            ratio=x5,
            coefficient=1.0,
            explanation=(
                "Miara rotacji aktywów."
                if x5 is not None else
                "Brak revenue lub total_assets."
            ),
            required_fields=["revenue", "total_assets"],
        ),
    ]

    available_components = sum(1 for item in components if item["available"])
    complete = available_components == 5
    z_score = (
        sum(float(item["contribution"]) for item in components)
        if complete
        else None
    )
    zone = _zone(z_score)

    warnings = list(pair.get("warnings") or [])
    if not complete:
        unavailable = [item["code"] for item in components if not item["available"]]
        warnings.append(
            "Altman Z-Score nie jest kompletny; brak danych dla: "
            + ", ".join(unavailable)
            + "."
        )

    # This is the original public-manufacturer Z-score model. The application
    # reports the model variant explicitly instead of silently applying another
    # coefficient set to companies for which classification is unknown.
    warnings.append(
        "Zastosowano klasyczny Altman Z-Score dla publicznych spółek produkcyjnych; "
        "interpretuj ostrożnie dla banków, ubezpieczycieli i innych sektorów finansowych."
    )

    return {
        "market": pair["market"],
        "ticker": pair["ticker"],
        "period_end": current.get("period_end"),
        "model_variant": "PUBLIC_MANUFACTURING_ORIGINAL",
        "z_score": z_score,
        "zone": zone,
        "bankruptcy_risk": _risk_label(zone),
        "complete": complete,
        "available_components": available_components,
        "max_components": 5,
        "coverage_pct": round(available_components / 5.0 * 100.0, 1),
        "components": components,
        "warnings": warnings,
    }
