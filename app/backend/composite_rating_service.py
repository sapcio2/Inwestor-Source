from __future__ import annotations

import sqlite3
from typing import Any, Callable

from app.backend.altman import altman_z_score
from app.backend.beneish import beneish_m_score
from app.backend.composite_rating_adapters import composite_rating_from_engines
from app.backend.financial_growth import growth_summary
from app.backend.financial_health_score import financial_health_score
from app.backend.financial_ratios import latest_ratios
from app.backend.piotroski import piotroski_f_score


def _safe_call(
    name: str,
    runner: Callable[[], Any],
) -> tuple[Any | None, dict[str, str] | None]:
    try:
        return runner(), None
    except Exception as exc:
        return None, {
            "component": name,
            "error": str(exc),
        }


def _latest_fair_value(
    connection: sqlite3.Connection,
    *,
    market: str,
    ticker: str,
) -> dict[str, Any] | None:
    """Return latest usable Fair Value proposal without mutating state."""
    try:
        row = connection.execute(
            """
            SELECT proposed_fair_value, current_price, confidence_score,
                   status, created_at
            FROM fair_value_proposals
            WHERE UPPER(market)=UPPER(?) AND UPPER(ticker)=UPPER(?)
            ORDER BY created_at DESC, id DESC
            LIMIT 1
            """,
            (market, ticker),
        ).fetchone()
    except sqlite3.OperationalError:
        return None

    if row is None:
        return None

    if isinstance(row, sqlite3.Row):
        data = dict(row)
    else:
        data = {
            "proposed_fair_value": row[0],
            "current_price": row[1],
            "confidence_score": row[2],
            "status": row[3],
            "created_at": row[4],
        }

    return {
        "fair_value": data.get("proposed_fair_value"),
        "market_price": data.get("current_price"),
        "confidence_pct": data.get("confidence_score"),
        "source": "FAIR_VALUE_PROPOSAL",
        "explanation": (
            f"Status {data.get('status') or 'UNKNOWN'}"
            + (f" · {data.get('created_at')}" if data.get("created_at") else "")
        ),
    }


def _growth_payload(
    connection: sqlite3.Connection,
    *,
    market: str,
    ticker: str,
) -> dict[str, Any] | None:
    summary = growth_summary(
        connection,
        market=market,
        ticker=ticker,
        period_type="ANNUAL",
    )
    metrics = summary.get("metrics") or []
    by_metric = {
        str(item.get("metric") or ""): item
        for item in metrics
        if isinstance(item, dict)
    }

    values: list[float] = []
    for metric_name in ("revenue", "net_income", "free_cash_flow"):
        item = by_metric.get(metric_name) or {}
        value = (
            item.get("cagr_3y_pct")
            if item.get("cagr_3y_pct") is not None
            else item.get("yoy_pct")
        )
        if value is not None:
            values.append(float(value))

    if not values:
        return None

    average_growth = sum(values) / len(values)
    return {
        "revenue_growth_pct": (
            (by_metric.get("revenue") or {}).get("cagr_3y_pct")
            if (by_metric.get("revenue") or {}).get("cagr_3y_pct") is not None
            else (by_metric.get("revenue") or {}).get("yoy_pct")
        ),
        "earnings_growth_pct": (
            (by_metric.get("net_income") or {}).get("cagr_3y_pct")
            if (by_metric.get("net_income") or {}).get("cagr_3y_pct") is not None
            else (by_metric.get("net_income") or {}).get("yoy_pct")
        ),
        "free_cash_flow_growth_pct": (
            (by_metric.get("free_cash_flow") or {}).get("cagr_3y_pct")
            if (by_metric.get("free_cash_flow") or {}).get("cagr_3y_pct") is not None
            else (by_metric.get("free_cash_flow") or {}).get("yoy_pct")
        ),
        "coverage_pct": round(len(values) / 3.0 * 100.0, 1),
        "source": "FINANCIAL_GROWTH",
        "explanation": f"Średni dostępny wzrost: {average_growth:.2f}%.",
    }


def _quality_ratio_payload(
    connection: sqlite3.Connection,
    *,
    market: str,
    ticker: str,
) -> dict[str, Any] | None:
    ratios = latest_ratios(
        connection,
        market=market,
        ticker=ticker,
        period_type="ANNUAL",
    )
    item = ratios.get("item") if isinstance(ratios, dict) else None
    if not item:
        return None

    scores: list[float] = []

    roe = item.get("roe_pct")
    if roe is not None:
        scores.append(max(0.0, min(100.0, 50.0 + float(roe) * 2.0)))

    roic = item.get("roic_pct")
    if roic is not None:
        scores.append(max(0.0, min(100.0, 50.0 + float(roic) * 2.0)))

    current_ratio = item.get("current_ratio")
    if current_ratio is not None:
        scores.append(max(0.0, min(100.0, float(current_ratio) / 2.0 * 100.0)))

    debt_to_equity = item.get("debt_to_equity")
    if debt_to_equity is not None:
        scores.append(max(0.0, min(100.0, 100.0 - float(debt_to_equity) * 50.0)))

    if not scores:
        return None

    return {
        "quality_score": round(sum(scores) / len(scores), 3),
        "coverage_pct": round(len(scores) / 4.0 * 100.0, 1),
        "source": "FINANCIAL_RATIOS",
    }


def composite_rating_service(
    connection: sqlite3.Connection,
    *,
    market: str,
    ticker: str,
) -> dict[str, Any]:
    """Calculate Composite Rating for one real instrument.

    The service is read-only. Each engine is isolated: failure of one engine
    reduces coverage but does not prevent a partial Composite Rating.
    """
    market = str(market or "").strip().upper()
    ticker = str(ticker or "").strip().upper()
    if not market or not ticker:
        raise ValueError("Rynek i ticker są wymagane.")

    errors: list[dict[str, str]] = []

    valuation, error = _safe_call(
        "VALUATION",
        lambda: _latest_fair_value(
            connection,
            market=market,
            ticker=ticker,
        ),
    )
    if error:
        errors.append(error)

    health, error = _safe_call(
        "FINANCIAL_HEALTH",
        lambda: financial_health_score(
            connection,
            market=market,
            ticker=ticker,
        ),
    )
    if error:
        errors.append(error)

    growth, error = _safe_call(
        "GROWTH",
        lambda: _growth_payload(
            connection,
            market=market,
            ticker=ticker,
        ),
    )
    if error:
        errors.append(error)

    piotroski, error = _safe_call(
        "PIOTROSKI",
        lambda: piotroski_f_score(
            connection,
            market=market,
            ticker=ticker,
        ),
    )
    if error:
        errors.append(error)

    altman, error = _safe_call(
        "ALTMAN",
        lambda: altman_z_score(
            connection,
            market=market,
            ticker=ticker,
        ),
    )
    if error:
        errors.append(error)

    beneish, error = _safe_call(
        "BENEISH",
        lambda: beneish_m_score(
            connection,
            market=market,
            ticker=ticker,
        ),
    )
    if error:
        errors.append(error)

    ratios, error = _safe_call(
        "RATIOS",
        lambda: _quality_ratio_payload(
            connection,
            market=market,
            ticker=ticker,
        ),
    )
    if error:
        errors.append(error)

    result = composite_rating_from_engines(
        valuation=valuation,
        financial_health=health,
        growth=growth,
        piotroski=piotroski,
        altman=altman,
        beneish=beneish,
        ratios=ratios,
    )

    return {
        "market": market,
        "ticker": ticker,
        **result,
        "errors": errors,
        "engine_status": {
            "valuation": valuation is not None,
            "financial_health": health is not None,
            "growth": growth is not None,
            "piotroski": piotroski is not None,
            "altman": altman is not None,
            "beneish": beneish is not None,
            "ratios": ratios is not None,
        },
    }
