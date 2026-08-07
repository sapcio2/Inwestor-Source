from __future__ import annotations

import sqlite3
from datetime import date
from typing import Any


METRICS: tuple[tuple[str, str], ...] = (
    ("revenue", "Revenue"),
    ("eps", "EPS"),
    ("net_income", "Net Income"),
    ("free_cash_flow", "Free Cash Flow"),
    ("ebit", "EBIT"),
    ("ebitda", "EBITDA"),
)


def _safe_float(value: Any) -> float | None:
    if value is None:
        return None
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def _pct_change(current: Any, previous: Any) -> float | None:
    current = _safe_float(current)
    previous = _safe_float(previous)
    if current is None or previous is None or previous == 0:
        return None
    return (current / previous - 1.0) * 100.0


def _cagr(current: Any, previous: Any, years: float) -> float | None:
    current = _safe_float(current)
    previous = _safe_float(previous)
    try:
        years = float(years)
    except (TypeError, ValueError):
        return None
    if current is None or previous is None or years <= 0:
        return None
    # Standard CAGR is not meaningful for zero/negative endpoints.
    if current <= 0 or previous <= 0:
        return None
    return ((current / previous) ** (1.0 / years) - 1.0) * 100.0


def _parse_date(value: Any) -> date | None:
    try:
        return date.fromisoformat(str(value)[:10])
    except (TypeError, ValueError):
        return None


def _years_between(newer: Any, older: Any) -> float | None:
    newer_date = _parse_date(newer)
    older_date = _parse_date(older)
    if newer_date is None or older_date is None:
        return None
    days = (newer_date - older_date).days
    if days <= 0:
        return None
    return days / 365.2425


def _previous_yoy_row(rows: list[dict[str, Any]], latest_index: int, period_type: str) -> dict[str, Any] | None:
    latest = rows[latest_index]
    latest_year = latest.get("fiscal_year")
    latest_quarter = latest.get("fiscal_quarter")
    if latest_year is not None:
        target_year = int(latest_year) - 1
        for row in reversed(rows[:latest_index]):
            if row.get("fiscal_year") != target_year:
                continue
            if period_type == "QUARTERLY" and latest_quarter is not None:
                if row.get("fiscal_quarter") != latest_quarter:
                    continue
            return row

    # Safe fallback when fiscal metadata is incomplete: choose period nearest one year earlier.
    latest_date = _parse_date(latest.get("period_end"))
    if latest_date is None:
        return rows[latest_index - 1] if latest_index else None
    candidates: list[tuple[int, dict[str, Any]]] = []
    for row in rows[:latest_index]:
        row_date = _parse_date(row.get("period_end"))
        if row_date is None:
            continue
        distance = abs((latest_date - row_date).days - 365)
        if 250 <= (latest_date - row_date).days <= 480:
            candidates.append((distance, row))
    return min(candidates, key=lambda item: item[0])[1] if candidates else None


def _baseline_for_years(rows: list[dict[str, Any]], latest: dict[str, Any], years: int) -> dict[str, Any] | None:
    latest_date = _parse_date(latest.get("period_end"))
    if latest_date is None:
        return None
    candidates: list[tuple[float, dict[str, Any]]] = []
    for row in rows:
        row_date = _parse_date(row.get("period_end"))
        if row_date is None or row_date >= latest_date:
            continue
        elapsed = (latest_date - row_date).days / 365.2425
        # Accept a moderate window because reporting dates can shift.
        if years - 0.60 <= elapsed <= years + 0.60:
            candidates.append((abs(elapsed - years), row))
    return min(candidates, key=lambda item: item[0])[1] if candidates else None


def _trend(values: list[float]) -> str:
    if len(values) < 2:
        return "SIDEWAYS"
    first, last = values[0], values[-1]
    denominator = abs(first) if first != 0 else max(abs(last), 1.0)
    total_change_pct = (last - first) / denominator * 100.0
    deltas = [b - a for a, b in zip(values, values[1:])]
    positives = sum(delta > 0 for delta in deltas)
    negatives = sum(delta < 0 for delta in deltas)

    if abs(total_change_pct) <= 5.0:
        return "SIDEWAYS"
    if total_change_pct > 5.0 and positives >= negatives:
        return "UP"
    if total_change_pct < -5.0 and negatives >= positives:
        return "DOWN"
    return "SIDEWAYS"


def _consecutive_growth(values: list[float]) -> int:
    if len(values) < 2:
        return 0
    count = 0
    for newer_index in range(len(values) - 1, 0, -1):
        if values[newer_index] > values[newer_index - 1]:
            count += 1
        else:
            break
    return count


def _metric_summary(rows: list[dict[str, Any]], field: str, label: str, period_type: str) -> dict[str, Any]:
    usable = [row for row in rows if _safe_float(row.get(field)) is not None]
    if not usable:
        return {
            "metric": field,
            "label": label,
            "latest_value": None,
            "yoy_pct": None,
            "cagr_3y_pct": None,
            "cagr_5y_pct": None,
            "trend": "SIDEWAYS",
            "consecutive_growth_periods": 0,
        }

    latest = usable[-1]
    latest_index = rows.index(latest)
    previous = _previous_yoy_row(rows, latest_index, period_type)
    baseline_3 = _baseline_for_years(usable, latest, 3)
    baseline_5 = _baseline_for_years(usable, latest, 5)

    recent_values = [_safe_float(row.get(field)) for row in usable[-5:]]
    recent_values = [value for value in recent_values if value is not None]

    # CAGR 3Y/5Y uses the nominal investment horizon once the matching
    # baseline report has been selected. Using exact day counts makes leap
    # years distort a mathematically exact 3- or 5-year CAGR.
    return {
        "metric": field,
        "label": label,
        "latest_value": _safe_float(latest.get(field)),
        "yoy_pct": _pct_change(latest.get(field), previous.get(field)) if previous else None,
        "cagr_3y_pct": _cagr(latest.get(field), baseline_3.get(field), 3.0) if baseline_3 else None,
        "cagr_5y_pct": _cagr(latest.get(field), baseline_5.get(field), 5.0) if baseline_5 else None,
        "trend": _trend(recent_values),
        "consecutive_growth_periods": _consecutive_growth(recent_values),
    }


def _fetch_rows(
    connection: sqlite3.Connection,
    *,
    market: str,
    ticker: str,
    period_type: str,
    limit: int = 40,
) -> list[dict[str, Any]]:
    market = str(market or "").strip().upper()
    ticker = str(ticker or "").strip().upper()
    period_type = str(period_type or "ANNUAL").strip().upper()
    if not market or not ticker:
        raise ValueError("market and ticker are required")
    if period_type not in {"ANNUAL", "QUARTERLY"}:
        raise ValueError("period_type must be ANNUAL or QUARTERLY")

    cursor = connection.execute(
        """
        SELECT market, ticker, period_end, period_type, fiscal_year, fiscal_quarter,
               currency, revenue, ebitda, ebit, net_income, eps, free_cash_flow, source
        FROM financial_statements
        WHERE UPPER(market)=? AND UPPER(ticker)=? AND period_type=?
        ORDER BY period_end ASC
        LIMIT ?
        """,
        (market, ticker, period_type, max(2, min(int(limit), 200))),
    )
    columns = [item[0] for item in cursor.description]
    return [
        dict(row) if isinstance(row, sqlite3.Row) else dict(zip(columns, row))
        for row in cursor.fetchall()
    ]


def growth_summary(
    connection: sqlite3.Connection,
    *,
    market: str,
    ticker: str,
    period_type: str = "ANNUAL",
) -> dict[str, Any]:
    period_type = str(period_type or "ANNUAL").strip().upper()
    rows = _fetch_rows(
        connection,
        market=market,
        ticker=ticker,
        period_type=period_type,
    )
    latest = rows[-1] if rows else None
    return {
        "market": str(market or "").upper(),
        "ticker": str(ticker or "").upper(),
        "period_type": period_type,
        "latest_period_end": latest.get("period_end") if latest else None,
        "currency": (latest.get("currency") or "") if latest else "",
        "metrics": [
            _metric_summary(rows, field, label, period_type)
            for field, label in METRICS
        ],
    }


def growth_history(
    connection: sqlite3.Connection,
    *,
    market: str,
    ticker: str,
    metric: str = "revenue",
    period_type: str = "ANNUAL",
    limit: int = 20,
) -> dict[str, Any]:
    allowed = {field for field, _ in METRICS}
    metric = str(metric or "revenue").strip()
    if metric not in allowed:
        raise ValueError(f"metric must be one of: {', '.join(sorted(allowed))}")
    period_type = str(period_type or "ANNUAL").strip().upper()
    rows = _fetch_rows(
        connection,
        market=market,
        ticker=ticker,
        period_type=period_type,
        limit=max(2, min(int(limit), 100)),
    )
    items: list[dict[str, Any]] = []
    for index, row in enumerate(rows):
        previous = _previous_yoy_row(rows, index, period_type)
        value = _safe_float(row.get(metric))
        items.append({
            "period_end": row.get("period_end"),
            "fiscal_year": row.get("fiscal_year"),
            "fiscal_quarter": row.get("fiscal_quarter"),
            "value": value,
            "yoy_pct": _pct_change(value, previous.get(metric)) if previous else None,
        })
    return {
        "market": str(market or "").upper(),
        "ticker": str(ticker or "").upper(),
        "metric": metric,
        "period_type": period_type,
        "total": len(items),
        "items": items,
    }


def universe_growth(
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
        summary = growth_summary(
            connection,
            market=row[0],
            ticker=row[1],
            period_type=period_type,
        )
        if summary["latest_period_end"] is not None:
            items.append(summary)
    return {"total": len(items), "items": items}
