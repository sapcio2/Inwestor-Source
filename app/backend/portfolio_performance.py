from __future__ import annotations

from typing import Any

from app.services.performance import BENCHMARKS, performance_metrics


def build_portfolio_performance(
    connection,
    *,
    user_id: int,
) -> dict[str, Any]:
    """Current-user Performance foundation for Web."""
    metrics = performance_metrics(connection, user_id=int(user_id))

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
            "sharpe": metrics.get("sharpe"),
            "sortino": metrics.get("sortino"),
            "snapshot_count": int(metrics.get("snapshot_count") or 0),
        },
        "monthly_returns": monthly,
        "benchmarks": [
            {"name": str(name), "provider_ticker": str(symbol)}
            for name, symbol in BENCHMARKS.items()
        ],
        "history": [],
        "benchmark_returns": [],
        "decision_statistics": None,
    }
