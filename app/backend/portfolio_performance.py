from __future__ import annotations

from typing import Any

from app.services.performance import (
    decision_statistics,
    BENCHMARKS,
    benchmark_frame,
    benchmark_returns,
    normalized_comparison,
    performance_metrics,
    save_user_daily_snapshot,
    user_snapshot_frame,
)


def _history_rows(frame) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for index, row in frame.iterrows():
        rows.append(
            {
                "date": index.date().isoformat(),
                "value": float(row["value"]),
                "gain": float(row["gain"]),
                "position_count": int(row["position_count"]),
            }
        )
    return rows


def _comparison_frame(connection, frame):
    if frame.empty:
        return normalized_comparison(frame, {})
    series = {name: benchmark_frame(connection, name) for name in BENCHMARKS}
    return normalized_comparison(frame, series)


def _benchmark_rows(comparison) -> list[dict[str, Any]]:
    if comparison.empty or len(comparison) < 2:
        return []
    returns = benchmark_returns(comparison)
    portfolio = next(
        (float(item["return_pct"]) for item in returns if item["name"] == "Portfel"),
        None,
    )
    result = []
    for item in returns:
        if item["name"] == "Portfel":
            continue
        value = float(item["return_pct"])
        result.append(
            {
                "name": str(item["name"]),
                "return_pct": value,
                "portfolio_return_pct": portfolio,
                "difference_pp": float(portfolio - value) if portfolio is not None else None,
                "outperformed": bool(portfolio > value) if portfolio is not None else None,
            }
        )
    return result


def _comparison_rows(comparison) -> list[dict[str, Any]]:
    if comparison.empty:
        return []
    rows: list[dict[str, Any]] = []
    for index, row in comparison.iterrows():
        item: dict[str, Any] = {"date": index.date().isoformat()}
        for column in comparison.columns:
            value = row.get(column)
            if value is not None and value == value:
                item[str(column)] = float(value)
        rows.append(item)
    return rows


def build_portfolio_performance(connection, *, user_id: int) -> dict[str, Any]:
    """Current-user Performance with private history and global benchmarks."""
    uid = int(user_id)
    save_user_daily_snapshot(connection, user_id=uid)
    frame = user_snapshot_frame(connection, user_id=uid)
    metrics = performance_metrics(connection, frame=frame, user_id=uid)
    comparison = _comparison_frame(connection, frame)
    if hasattr(connection, "execute"):
        decision_stats = decision_statistics(connection, user_id=uid)
    else:
        decision_stats = {
            "scope": "current-user",
            "user_id": uid,
            "count": 0,
            "positive": 0,
            "average_return": 0.0,
            "after_7": {"count": 0, "success_rate": 0.0},
            "after_30": {"count": 0, "success_rate": 0.0},
            "after_90": {"count": 0, "success_rate": 0.0},
            "best": [],
            "worst": [],
            "rows": [],
        }

    monthly = [
        {
            "month": str(row.get("month") or ""),
            "return_pct": float(row.get("return_pct") or 0.0),
        }
        for row in (metrics.get("monthly_returns") or [])
    ]

    return {
        "scope": "current-user",
        "history_is_private": True,
        "metrics": {
            "current_value": float(metrics.get("current_value") or 0.0),
            "total_return_pct": metrics.get("total_return_pct"),
            "xirr_pct": metrics.get("xirr_pct"),
            "cagr_pct": metrics.get("cagr_pct"),
            "max_drawdown_pct": metrics.get("max_drawdown_pct"),
            "volatility_pct": metrics.get("volatility_pct"),
            "sharpe": metrics.get("sharpe"),
            "sortino": metrics.get("sortino"),
            "best_month_pct": metrics.get("best_month_pct"),
            "worst_month_pct": metrics.get("worst_month_pct"),
            "snapshot_count": int(metrics.get("snapshot_count") or 0),
        },
        "monthly_returns": monthly,
        "benchmarks": [
            {"name": str(name), "provider_ticker": str(symbol)}
            for name, symbol in BENCHMARKS.items()
        ],
        "history": _history_rows(frame),
        "comparison": _comparison_rows(comparison),
        "benchmark_returns": _benchmark_rows(comparison),
        "decision_statistics": decision_stats,
    }
