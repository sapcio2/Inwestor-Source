from __future__ import annotations

import math
import sqlite3
from dataclasses import dataclass, asdict
from typing import Any

from app.backend.financial_growth import growth_summary


@dataclass(frozen=True)
class DCFAssumptions:
    forecast_years: int = 10
    forecast_growth_pct: float | None = None
    wacc_pct: float = 10.0
    terminal_growth_pct: float = 2.5
    margin_of_safety_pct: float = 20.0


def _number(value: Any) -> float | None:
    try:
        value = float(value)
    except (TypeError, ValueError):
        return None
    return value if math.isfinite(value) else None


def _latest_statement(connection: sqlite3.Connection, market: str, ticker: str) -> dict[str, Any]:
    cursor = connection.execute(
        """
        SELECT *
        FROM financial_statements
        WHERE UPPER(market)=UPPER(?) AND UPPER(ticker)=UPPER(?)
          AND period_type='ANNUAL'
        ORDER BY period_end DESC
        LIMIT 1
        """,
        (market, ticker),
    )
    row = cursor.fetchone()
    if row is None:
        raise ValueError(f"Brak rocznego sprawozdania finansowego dla {market}:{ticker}.")
    if isinstance(row, sqlite3.Row):
        return dict(row)
    return dict(zip((item[0] for item in cursor.description), row))


def _fundamental(connection: sqlite3.Connection, market: str, ticker: str) -> dict[str, Any] | None:
    try:
        cursor = connection.execute(
            """
            SELECT *
            FROM fundamentals
            WHERE UPPER(market)=UPPER(?) AND UPPER(ticker)=UPPER(?)
            ORDER BY updated_at DESC
            LIMIT 1
            """,
            (market, ticker),
        )
    except sqlite3.OperationalError:
        return None
    row = cursor.fetchone()
    if row is None:
        return None
    if isinstance(row, sqlite3.Row):
        return dict(row)
    return dict(zip((item[0] for item in cursor.description), row))


def _latest_price(connection: sqlite3.Connection, ticker: str) -> float | None:
    try:
        row = connection.execute(
            "SELECT price FROM quotes WHERE UPPER(ticker)=UPPER(?) LIMIT 1",
            (ticker,),
        ).fetchone()
    except sqlite3.OperationalError:
        return None
    return _number(row[0]) if row else None


def _derived_growth(connection: sqlite3.Connection, market: str, ticker: str) -> tuple[float, str, list[str]]:
    warnings: list[str] = []
    try:
        summary = growth_summary(
            connection,
            market=market,
            ticker=ticker,
            period_type="ANNUAL",
        )
    except (ValueError, sqlite3.OperationalError):
        summary = {"metrics": []}
    fcf = next((item for item in summary.get("metrics", []) if item.get("metric") == "free_cash_flow"), None)
    for field, label in (("cagr_5y_pct", "FCF CAGR 5Y"), ("cagr_3y_pct", "FCF CAGR 3Y"), ("yoy_pct", "FCF YoY")):
        value = _number(fcf.get(field)) if fcf else None
        if value is not None:
            clipped = min(max(value, -5.0), 15.0)
            if clipped != value:
                warnings.append(f"{label} {value:.2f}% ograniczono do konserwatywnego zakresu -5%..15%.")
            return clipped, label, warnings
    warnings.append("Brak wystarczającej historii FCF; zastosowano jawne założenie wzrostu 3,0%.")
    return 3.0, "DEFAULT_ASSUMPTION", warnings


def _shares_outstanding(
    connection: sqlite3.Connection,
    *,
    market: str,
    ticker: str,
    price: float | None,
    fundamental: dict[str, Any] | None,
) -> tuple[float | None, str]:
    if fundamental:
        for key in ("shares_outstanding", "sharesOutstanding"):
            shares = _number(fundamental.get(key))
            if shares and shares > 0:
                return shares, key
        market_cap = _number(fundamental.get("market_cap"))
        if market_cap and market_cap > 0 and price and price > 0:
            return market_cap / price, "market_cap/current_price"
    return None, ""


def calculate_dcf(
    *,
    free_cash_flow: float,
    total_debt: float = 0.0,
    cash: float = 0.0,
    shares_outstanding: float | None,
    assumptions: DCFAssumptions,
) -> dict[str, Any]:
    fcf = _number(free_cash_flow)
    debt = _number(total_debt) or 0.0
    cash = _number(cash) or 0.0
    shares = _number(shares_outstanding)
    growth = _number(assumptions.forecast_growth_pct)
    wacc = _number(assumptions.wacc_pct)
    terminal_growth = _number(assumptions.terminal_growth_pct)
    margin = _number(assumptions.margin_of_safety_pct)

    if fcf is None or fcf <= 0:
        raise ValueError("DCF wymaga dodatniego Free Cash Flow.")
    if growth is None:
        raise ValueError("Brak założenia wzrostu FCF.")
    if wacc is None or wacc <= 0:
        raise ValueError("WACC musi być większy od 0%.")
    if terminal_growth is None:
        raise ValueError("Brak terminal growth.")
    if wacc <= terminal_growth:
        raise ValueError("WACC musi być większy od terminal growth.")
    years = int(assumptions.forecast_years)
    if years < 1 or years > 20:
        raise ValueError("Forecast years musi mieścić się w zakresie 1..20.")
    if margin is None or margin < 0 or margin >= 100:
        raise ValueError("Margin of safety musi mieścić się w zakresie 0..99%.")

    g = growth / 100.0
    r = wacc / 100.0
    tg = terminal_growth / 100.0

    forecast: list[dict[str, Any]] = []
    pv_sum = 0.0
    projected_fcf = fcf
    for year in range(1, years + 1):
        projected_fcf *= 1.0 + g
        discount_factor = (1.0 + r) ** year
        present_value = projected_fcf / discount_factor
        pv_sum += present_value
        forecast.append(
            {
                "year": year,
                "free_cash_flow": projected_fcf,
                "discount_factor": discount_factor,
                "present_value": present_value,
            }
        )

    terminal_value = projected_fcf * (1.0 + tg) / (r - tg)
    terminal_present_value = terminal_value / ((1.0 + r) ** years)
    enterprise_value = pv_sum + terminal_present_value
    net_debt = debt - cash
    equity_value = enterprise_value - net_debt

    intrinsic_value_per_share = None
    if shares is not None and shares > 0:
        intrinsic_value_per_share = equity_value / shares

    mos_value_per_share = None
    if intrinsic_value_per_share is not None:
        mos_value_per_share = intrinsic_value_per_share * (1.0 - margin / 100.0)

    return {
        "forecast": forecast,
        "terminal_value": terminal_value,
        "terminal_present_value": terminal_present_value,
        "enterprise_value": enterprise_value,
        "net_debt": net_debt,
        "equity_value": equity_value,
        "intrinsic_value_per_share": intrinsic_value_per_share,
        "margin_of_safety_value_per_share": mos_value_per_share,
    }


def dcf_valuation(
    connection: sqlite3.Connection,
    *,
    market: str,
    ticker: str,
    assumptions: DCFAssumptions | None = None,
) -> dict[str, Any]:
    market = str(market or "").strip().upper()
    ticker = str(ticker or "").strip().upper()
    if not market or not ticker:
        raise ValueError("market and ticker are required")

    statement = _latest_statement(connection, market, ticker)
    fcf = _number(statement.get("free_cash_flow"))
    if fcf is None or fcf <= 0:
        raise ValueError(f"Brak dodatniego FCF w najnowszym raporcie dla {market}:{ticker}.")

    warnings: list[str] = []
    growth_source = "USER"
    if assumptions is None:
        growth, growth_source, growth_warnings = _derived_growth(connection, market, ticker)
        warnings.extend(growth_warnings)
        assumptions = DCFAssumptions(forecast_growth_pct=growth)
    elif assumptions.forecast_growth_pct is None:
        growth, growth_source, growth_warnings = _derived_growth(connection, market, ticker)
        warnings.extend(growth_warnings)
        assumptions = DCFAssumptions(
            forecast_years=assumptions.forecast_years,
            forecast_growth_pct=growth,
            wacc_pct=assumptions.wacc_pct,
            terminal_growth_pct=assumptions.terminal_growth_pct,
            margin_of_safety_pct=assumptions.margin_of_safety_pct,
        )

    debt = _number(statement.get("total_debt")) or 0.0
    cash = _number(statement.get("cash_and_cash_equivalents")) or 0.0
    fundamental = _fundamental(connection, market, ticker)
    price = _latest_price(connection, ticker)
    shares, shares_source = _shares_outstanding(
        connection,
        market=market,
        ticker=ticker,
        price=price,
        fundamental=fundamental,
    )
    if shares is None:
        warnings.append("Brak liczby akcji; DCF policzy wartość przedsiębiorstwa i kapitału, ale nie wartość na akcję.")

    result = calculate_dcf(
        free_cash_flow=fcf,
        total_debt=debt,
        cash=cash,
        shares_outstanding=shares,
        assumptions=assumptions,
    )
    intrinsic = result["intrinsic_value_per_share"]
    upside_pct = None
    if intrinsic is not None and price and price > 0:
        upside_pct = (intrinsic / price - 1.0) * 100.0

    return {
        "market": market,
        "ticker": ticker,
        "currency": str(statement.get("currency") or (fundamental or {}).get("currency") or ""),
        "period_end": statement.get("period_end"),
        "base_free_cash_flow": fcf,
        "total_debt": debt,
        "cash_and_cash_equivalents": cash,
        "shares_outstanding": shares,
        "shares_source": shares_source,
        "current_price": price,
        "growth_source": growth_source,
        "assumptions": asdict(assumptions),
        **result,
        "upside_pct": upside_pct,
        "warnings": warnings,
    }
