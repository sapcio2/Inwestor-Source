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


def _criterion(
    *,
    code: str,
    label: str,
    value: float | bool | None,
    passed: bool | None,
    explanation: str,
    required_fields: list[str],
) -> dict[str, Any]:
    return {
        "code": code,
        "label": label,
        "available": passed is not None,
        "passed": passed,
        "point": 1 if passed is True else 0,
        "value": value,
        "explanation": explanation,
        "required_fields": required_fields,
    }


def _shares_from_statement(statement: dict[str, Any] | None) -> float | None:
    if not statement:
        return None
    for field in (
        "shares_outstanding",
        "weighted_average_shares",
        "weighted_average_shares_diluted",
    ):
        value = _number(statement.get(field))
        if value is not None and value > 0:
            return value
    return None


def _historical_shares_from_fundamentals(
    connection: sqlite3.Connection,
    *,
    market: str,
    ticker: str,
) -> tuple[float | None, float | None]:
    # Optional compatibility path. Current schemas may not persist historical
    # share counts; when they do, use them. Otherwise criterion F7 remains
    # unavailable rather than being guessed.
    try:
        columns = {
            row[1] for row in connection.execute("PRAGMA table_info(fundamentals)")
        }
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


def _shares_pair(
    connection: sqlite3.Connection,
    *,
    market: str,
    ticker: str,
    current: dict[str, Any],
    previous: dict[str, Any] | None,
) -> tuple[float | None, float | None, str]:
    current_shares = _shares_from_statement(current)
    previous_shares = _shares_from_statement(previous)
    if current_shares is not None and previous_shares is not None:
        return current_shares, previous_shares, "FINANCIAL_STATEMENTS"

    fundamentals_current, fundamentals_previous = _historical_shares_from_fundamentals(
        connection,
        market=market,
        ticker=ticker,
    )
    if fundamentals_current is not None and fundamentals_previous is not None:
        return fundamentals_current, fundamentals_previous, "FUNDAMENTALS_HISTORY"

    return None, None, ""


def _rating(score: int | None) -> str:
    if score is None:
        return "INCOMPLETE"
    if score >= 8:
        return "STRONG"
    if score <= 2:
        return "WEAK"
    return "NEUTRAL"


def piotroski_f_score(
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

    current_assets = _number(current.get("total_assets"))
    previous_assets = _number(previous.get("total_assets")) if previous else None
    current_net_income = _number(current.get("net_income"))
    current_cfo = _number(current.get("operating_cash_flow"))

    current_roa = _safe_div(current_net_income, current_assets)
    previous_roa = _safe_div(
        previous.get("net_income") if previous else None,
        previous_assets,
    )

    # F1: positive return on assets.
    f1_passed = None if current_roa is None else current_roa > 0
    f1 = _criterion(
        code="F1_ROA_POSITIVE",
        label="ROA > 0",
        value=current_roa,
        passed=f1_passed,
        explanation=(
            "Dodatni zwrot z aktywów." if f1_passed is True
            else "ROA nie jest dodatnie." if f1_passed is False
            else "Brak danych net_income lub total_assets."
        ),
        required_fields=["net_income", "total_assets"],
    )

    # F2: positive operating cash flow.
    f2_passed = None if current_cfo is None else current_cfo > 0
    f2 = _criterion(
        code="F2_CFO_POSITIVE",
        label="Operating Cash Flow > 0",
        value=current_cfo,
        passed=f2_passed,
        explanation=(
            "Przepływy operacyjne są dodatnie." if f2_passed is True
            else "Przepływy operacyjne nie są dodatnie." if f2_passed is False
            else "Brak operating_cash_flow."
        ),
        required_fields=["operating_cash_flow"],
    )

    # F3: ROA improved year over year.
    delta_roa = (
        current_roa - previous_roa
        if current_roa is not None and previous_roa is not None
        else None
    )
    f3_passed = None if delta_roa is None else delta_roa > 0
    f3 = _criterion(
        code="F3_DELTA_ROA",
        label="Δ ROA > 0",
        value=delta_roa,
        passed=f3_passed,
        explanation=(
            "ROA poprawiło się rok do roku." if f3_passed is True
            else "ROA nie poprawiło się rok do roku." if f3_passed is False
            else "Brak danych do porównania ROA rok do roku."
        ),
        required_fields=[
            "current.net_income",
            "current.total_assets",
            "previous.net_income",
            "previous.total_assets",
        ],
    )

    # F4: cash earnings quality — CFO exceeds net income.
    accrual_quality = (
        current_cfo - current_net_income
        if current_cfo is not None and current_net_income is not None
        else None
    )
    f4_passed = None if accrual_quality is None else accrual_quality > 0
    f4 = _criterion(
        code="F4_CFO_GT_NET_INCOME",
        label="CFO > Net Income",
        value=accrual_quality,
        passed=f4_passed,
        explanation=(
            "Przepływy operacyjne przewyższają zysk netto." if f4_passed is True
            else "Przepływy operacyjne nie przewyższają zysku netto." if f4_passed is False
            else "Brak danych CFO lub net_income."
        ),
        required_fields=["operating_cash_flow", "net_income"],
    )

    # F5: leverage declined. We use total_debt / total_assets consistently
    # because the current statement model does not distinguish long-term debt.
    current_leverage = _safe_div(current.get("total_debt"), current_assets)
    previous_leverage = _safe_div(
        previous.get("total_debt") if previous else None,
        previous_assets,
    )
    delta_leverage = (
        current_leverage - previous_leverage
        if current_leverage is not None and previous_leverage is not None
        else None
    )
    f5_passed = None if delta_leverage is None else delta_leverage < 0
    f5 = _criterion(
        code="F5_LEVERAGE_DOWN",
        label="Δ Leverage < 0",
        value=delta_leverage,
        passed=f5_passed,
        explanation=(
            "Relacja zadłużenia do aktywów spadła." if f5_passed is True
            else "Relacja zadłużenia do aktywów nie spadła." if f5_passed is False
            else "Brak danych total_debt/total_assets dla dwóch okresów."
        ),
        required_fields=[
            "current.total_debt",
            "current.total_assets",
            "previous.total_debt",
            "previous.total_assets",
        ],
    )

    # F6: current ratio improved.
    current_ratio = _safe_div(
        current.get("current_assets"),
        current.get("current_liabilities"),
    )
    previous_ratio = _safe_div(
        previous.get("current_assets") if previous else None,
        previous.get("current_liabilities") if previous else None,
    )
    delta_current_ratio = (
        current_ratio - previous_ratio
        if current_ratio is not None and previous_ratio is not None
        else None
    )
    f6_passed = None if delta_current_ratio is None else delta_current_ratio > 0
    f6 = _criterion(
        code="F6_LIQUIDITY_UP",
        label="Δ Current Ratio > 0",
        value=delta_current_ratio,
        passed=f6_passed,
        explanation=(
            "Płynność bieżąca poprawiła się." if f6_passed is True
            else "Płynność bieżąca nie poprawiła się." if f6_passed is False
            else "Brak danych current_assets/current_liabilities dla dwóch okresów."
        ),
        required_fields=[
            "current.current_assets",
            "current.current_liabilities",
            "previous.current_assets",
            "previous.current_liabilities",
        ],
    )

    # F7: no dilution. Requires actual historical share counts.
    current_shares, previous_shares, shares_source = _shares_pair(
        connection,
        market=pair["market"],
        ticker=pair["ticker"],
        current=current,
        previous=previous,
    )
    shares_change = (
        current_shares - previous_shares
        if current_shares is not None and previous_shares is not None
        else None
    )
    f7_passed = None if shares_change is None else current_shares <= previous_shares
    f7 = _criterion(
        code="F7_NO_DILUTION",
        label="Brak rozwodnienia akcji",
        value=shares_change,
        passed=f7_passed,
        explanation=(
            f"Liczba akcji nie wzrosła ({shares_source})." if f7_passed is True
            else f"Liczba akcji wzrosła ({shares_source})." if f7_passed is False
            else "Brak historycznych danych shares_outstanding; kryterium nie jest zgadywane."
        ),
        required_fields=["current.shares_outstanding", "previous.shares_outstanding"],
    )

    # F8: gross margin improved.
    current_gross_margin = _safe_div(
        current.get("gross_profit"),
        current.get("revenue"),
    )
    previous_gross_margin = _safe_div(
        previous.get("gross_profit") if previous else None,
        previous.get("revenue") if previous else None,
    )
    delta_gross_margin = (
        current_gross_margin - previous_gross_margin
        if current_gross_margin is not None and previous_gross_margin is not None
        else None
    )
    f8_passed = None if delta_gross_margin is None else delta_gross_margin > 0
    f8 = _criterion(
        code="F8_GROSS_MARGIN_UP",
        label="Δ Gross Margin > 0",
        value=delta_gross_margin,
        passed=f8_passed,
        explanation=(
            "Marża brutto poprawiła się." if f8_passed is True
            else "Marża brutto nie poprawiła się." if f8_passed is False
            else "Brak gross_profit/revenue dla dwóch okresów."
        ),
        required_fields=[
            "current.gross_profit",
            "current.revenue",
            "previous.gross_profit",
            "previous.revenue",
        ],
    )

    # F9: asset turnover improved.
    current_turnover = _safe_div(current.get("revenue"), current_assets)
    previous_turnover = _safe_div(
        previous.get("revenue") if previous else None,
        previous_assets,
    )
    delta_turnover = (
        current_turnover - previous_turnover
        if current_turnover is not None and previous_turnover is not None
        else None
    )
    f9_passed = None if delta_turnover is None else delta_turnover > 0
    f9 = _criterion(
        code="F9_ASSET_TURNOVER_UP",
        label="Δ Asset Turnover > 0",
        value=delta_turnover,
        passed=f9_passed,
        explanation=(
            "Rotacja aktywów poprawiła się." if f9_passed is True
            else "Rotacja aktywów nie poprawiła się." if f9_passed is False
            else "Brak revenue/total_assets dla dwóch okresów."
        ),
        required_fields=[
            "current.revenue",
            "current.total_assets",
            "previous.revenue",
            "previous.total_assets",
        ],
    )

    criteria = [f1, f2, f3, f4, f5, f6, f7, f8, f9]
    available_points = sum(1 for item in criteria if item["available"])
    partial_score = sum(item["point"] for item in criteria if item["available"])
    complete = available_points == 9
    score = partial_score if complete else None

    warnings = list(pair.get("warnings") or [])
    if not complete:
        unavailable = [item["code"] for item in criteria if not item["available"]]
        warnings.append(
            "Piotroski F-Score nie jest kompletny; brak danych dla: "
            + ", ".join(unavailable)
            + "."
        )

    return {
        "market": pair["market"],
        "ticker": pair["ticker"],
        "current_period_end": current.get("period_end"),
        "previous_period_end": previous.get("period_end") if previous else None,
        "score": score,
        "partial_score": partial_score,
        "available_points": available_points,
        "max_points": 9,
        "coverage_pct": round(available_points / 9.0 * 100.0, 1),
        "complete": complete,
        "rating": _rating(score),
        "criteria": criteria,
        "warnings": warnings,
    }
