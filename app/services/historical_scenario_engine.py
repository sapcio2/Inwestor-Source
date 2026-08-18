from __future__ import annotations

from bisect import bisect_left
from datetime import date, timedelta
import math
import sqlite3
from typing import Any

from app.services.historical_prices import read_instrument_history

DEFAULT_HORIZON_MONTHS = 12
MIN_RELIABLE_WINDOWS = 30


def _float(value: Any, default: float = 0.0) -> float:
    try:
        return float(value) if value is not None else default
    except (TypeError, ValueError):
        return default


def _percentile(values: list[float], percentile: float) -> float | None:
    if not values:
        return None
    ordered = sorted(float(value) for value in values)
    if len(ordered) == 1:
        return ordered[0]
    p = max(0.0, min(100.0, float(percentile)))
    rank = (len(ordered) - 1) * p / 100.0
    lo = int(math.floor(rank))
    hi = int(math.ceil(rank))
    if lo == hi:
        return ordered[lo]
    frac = rank - lo
    return ordered[lo] + (ordered[hi] - ordered[lo]) * frac


def _window_max_drawdown_pct(prices: list[float]) -> float:
    if not prices:
        return 0.0
    peak = float(prices[0])
    worst = 0.0
    for raw in prices:
        price = float(raw)
        peak = max(peak, price)
        if peak > 0:
            worst = min(worst, (price / peak - 1.0) * 100.0)
    return worst


def _rounded(value: float | None, digits: int = 2) -> float | None:
    return round(float(value), digits) if value is not None else None


def analyze_historical_scenario(
    connection: sqlite3.Connection,
    *,
    ticker: str,
    market: str = "",
    horizon_months: int = DEFAULT_HORIZON_MONTHS,
    quantity: float = 1.0,
    min_reliable_windows: int = MIN_RELIABLE_WINDOWS,
) -> dict[str, Any]:
    ticker = str(ticker or "").strip().upper()
    market = str(market or "").strip().upper()
    if not ticker:
        raise ValueError("ticker is required")

    horizon_months = int(horizon_months or DEFAULT_HORIZON_MONTHS)
    if horizon_months not in {3, 6, 12, 24}:
        raise ValueError("horizon_months must be one of: 3, 6, 12, 24")

    quantity = max(0.0, _float(quantity, 1.0))
    if quantity <= 0:
        raise ValueError("quantity must be greater than zero")

    history = read_instrument_history(
        connection, ticker=ticker, market=market, limit=10000
    )

    points: list[tuple[date, float]] = []
    for item in history.get("items") or []:
        try:
            d = date.fromisoformat(str(item.get("date") or "")[:10])
            close = float(item.get("close"))
        except (TypeError, ValueError):
            continue
        if close > 0:
            points.append((d, close))

    points = sorted({d: close for d, close in points}.items())

    base = {
        "status": "INSUFFICIENT_HISTORY",
        "ticker": history.get("ticker") or ticker,
        "market": history.get("market") or market,
        "currency": history.get("currency") or "",
        "horizon_months": horizon_months,
        "data_points": len(points),
        "history_from": points[0][0].isoformat() if points else "",
        "history_to": points[-1][0].isoformat() if points else "",
        "window_count": 0,
        "minimum_reliable_windows": int(min_reliable_windows),
        "methodology": "OVERLAPPING_CALENDAR_WINDOWS",
        "disclaimer": (
            "To statystyka historyczna, nie prognoza przyszłej ceny ani "
            "rekomendacja inwestycyjna."
        ),
    }

    if len(points) < 2:
        return {
            **base,
            "reason": "Brak wystarczającej lokalnej historii cen.",
            "return_stats": {},
            "drawdown_stats": {},
            "best_period": None,
            "worst_period": None,
            "reference": None,
        }

    horizon_days = max(1, round(horizon_months * 365.25 / 12.0))
    dates = [x[0] for x in points]
    closes = [x[1] for x in points]

    windows = []
    for i, start_date in enumerate(dates):
        target = start_date + timedelta(days=horizon_days)
        j = bisect_left(dates, target, lo=i + 1)
        if j >= len(points):
            break
        start_price = closes[i]
        end_price = closes[j]
        ret = (end_price / start_price - 1.0) * 100.0
        dd = _window_max_drawdown_pct(closes[i:j + 1])
        windows.append({
            "start_date": start_date.isoformat(),
            "end_date": dates[j].isoformat(),
            "start_price": start_price,
            "end_price": end_price,
            "return_pct": ret,
            "max_drawdown_pct": dd,
        })

    base["window_count"] = len(windows)
    latest_close = closes[-1]

    if not windows:
        return {
            **base,
            "reason": f"Historia nie obejmuje pełnego horyzontu {horizon_months} mies.",
            "return_stats": {},
            "drawdown_stats": {},
            "best_period": None,
            "worst_period": None,
            "reference": {
                "latest_close": latest_close,
                "quantity": quantity,
                "current_value_native": latest_close * quantity,
            },
        }

    returns = [w["return_pct"] for w in windows]
    drawdowns = [w["max_drawdown_pct"] for w in windows]
    best = max(windows, key=lambda w: w["return_pct"])
    worst = min(windows, key=lambda w: w["return_pct"])

    p10 = _percentile(returns, 10)
    p25 = _percentile(returns, 25)
    median = _percentile(returns, 50)
    p75 = _percentile(returns, 75)
    p90 = _percentile(returns, 90)

    def scenario_value(ret):
        return None if ret is None else latest_close * quantity * (1.0 + ret / 100.0)

    status = "OK" if len(windows) >= int(min_reliable_windows) else "INSUFFICIENT_HISTORY"
    reason = "" if status == "OK" else (
        f"Dostępnych jest tylko {len(windows)} pełnych okien; "
        f"minimum dla stabilnego podsumowania to {min_reliable_windows}."
    )

    return {
        **base,
        "status": status,
        "reason": reason,
        "return_stats": {
            "median_pct": _rounded(median),
            "p10_pct": _rounded(p10),
            "p25_pct": _rounded(p25),
            "p75_pct": _rounded(p75),
            "p90_pct": _rounded(p90),
            "positive_windows_pct": _rounded(
                sum(1 for value in returns if value > 0) / len(windows) * 100.0
            ),
            "best_pct": _rounded(best["return_pct"]),
            "worst_pct": _rounded(worst["return_pct"]),
        },
        "drawdown_stats": {
            "median_max_drawdown_pct": _rounded(_percentile(drawdowns, 50)),
            "p10_max_drawdown_pct": _rounded(_percentile(drawdowns, 10)),
            "worst_max_drawdown_pct": _rounded(min(drawdowns)),
        },
        "best_period": {
            **best,
            "start_price": _rounded(best["start_price"], 4),
            "end_price": _rounded(best["end_price"], 4),
            "return_pct": _rounded(best["return_pct"]),
            "max_drawdown_pct": _rounded(best["max_drawdown_pct"]),
        },
        "worst_period": {
            **worst,
            "start_price": _rounded(worst["start_price"], 4),
            "end_price": _rounded(worst["end_price"], 4),
            "return_pct": _rounded(worst["return_pct"]),
            "max_drawdown_pct": _rounded(worst["max_drawdown_pct"]),
        },
        "reference": {
            "latest_close": _rounded(latest_close, 4),
            "quantity": quantity,
            "current_value_native": _rounded(latest_close * quantity, 2),
            "scenario_values_native": {
                "p10": _rounded(scenario_value(p10), 2),
                "p25": _rounded(scenario_value(p25), 2),
                "median": _rounded(scenario_value(median), 2),
                "p75": _rounded(scenario_value(p75), 2),
                "p90": _rounded(scenario_value(p90), 2),
            },
        },
    }
