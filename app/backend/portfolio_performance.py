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


def _relative_benchmark_metrics(comparison, name: str) -> dict[str, Any]:
    # Risk/relative-return metrics from aligned daily observations.
    empty = {
        "relative_observation_count": 0,
        "tracking_error_pct": None,
        "information_ratio": None,
        "beta": None,
        "correlation": None,
    }
    if (
        comparison.empty
        or "Portfel" not in comparison.columns
        or name not in comparison.columns
    ):
        return empty

    pair = comparison[["Portfel", name]].dropna()
    returns = pair.pct_change().dropna()
    if len(returns) < 2:
        result = dict(empty)
        result["relative_observation_count"] = int(len(returns))
        return result

    portfolio_returns = returns["Portfel"].astype(float)
    benchmark_daily = returns[name].astype(float)
    active_returns = portfolio_returns - benchmark_daily

    active_std = float(active_returns.std())
    benchmark_var = float(benchmark_daily.var())
    portfolio_std = float(portfolio_returns.std())
    benchmark_std = float(benchmark_daily.std())

    tracking_error_pct = (
        active_std * (252.0 ** 0.5) * 100.0
        if active_std == active_std
        else None
    )
    information_ratio = (
        float(active_returns.mean()) / active_std * (252.0 ** 0.5)
        if active_std == active_std and active_std > 0
        else None
    )
    beta = (
        float(portfolio_returns.cov(benchmark_daily)) / benchmark_var
        if benchmark_var == benchmark_var and benchmark_var > 0
        else None
    )

    correlation = None
    if portfolio_std > 0 and benchmark_std > 0:
        candidate = float(portfolio_returns.corr(benchmark_daily))
        if candidate == candidate:
            correlation = candidate

    return {
        "relative_observation_count": int(len(returns)),
        "tracking_error_pct": tracking_error_pct,
        "information_ratio": information_ratio,
        "beta": beta,
        "correlation": correlation,
    }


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
        relative = _relative_benchmark_metrics(comparison, str(item["name"]))
        result.append(
            {
                "name": str(item["name"]),
                "return_pct": value,
                "portfolio_return_pct": portfolio,
                "difference_pp": float(portfolio - value) if portfolio is not None else None,
                "outperformed": bool(portfolio > value) if portfolio is not None else None,
                **relative,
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

    positive_months = sum(row["return_pct"] > 0 for row in monthly)
    monthly_summary = {
        "count": len(monthly),
        "positive_count": positive_months,
        "positive_rate_pct": (
            float(positive_months / len(monthly) * 100) if monthly else None
        ),
        "average_return_pct": (
            float(sum(row["return_pct"] for row in monthly) / len(monthly))
            if monthly else None
        ),
        "latest_month": monthly[-1]["month"] if monthly else None,
        "latest_return_pct": monthly[-1]["return_pct"] if monthly else None,
    }

    benchmark_rows = _benchmark_rows(comparison)
    portfolio_returns = [
        row["portfolio_return_pct"]
        for row in benchmark_rows
        if row.get("portfolio_return_pct") is not None
    ]
    best_benchmark = (
        max(benchmark_rows, key=lambda row: row["return_pct"])
        if benchmark_rows else None
    )
    differences = [
        float(row["difference_pp"])
        for row in benchmark_rows
        if row.get("difference_pp") is not None
    ]
    benchmark_summary = {
        "available_count": len(benchmark_rows),
        "portfolio_return_pct": (
            float(portfolio_returns[0]) if portfolio_returns else None
        ),
        "best_benchmark": (
            str(best_benchmark["name"]) if best_benchmark is not None else None
        ),
        "best_benchmark_return_pct": (
            float(best_benchmark["return_pct"]) if best_benchmark is not None else None
        ),
        "best_portfolio_advantage_pp": max(differences) if differences else None,
    }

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
        "monthly_summary": monthly_summary,
        "benchmarks": [
            {"name": str(name), "provider_ticker": str(symbol)}
            for name, symbol in BENCHMARKS.items()
        ],
        "history": _history_rows(frame),
        "comparison": _comparison_rows(comparison),
        "benchmark_returns": benchmark_rows,
        "benchmark_summary": benchmark_summary,
        "decision_statistics": decision_stats,
    }
