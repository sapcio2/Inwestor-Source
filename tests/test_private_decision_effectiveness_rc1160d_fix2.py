from __future__ import annotations

import sqlite3
import unittest
from unittest.mock import patch
import pandas as pd

from app.backend.portfolio_performance import build_portfolio_performance


class PrivateDecisionEffectivenessRC1160dFix2Tests(unittest.TestCase):
    def metrics(self):
        return {
            "current_value": 0.0,
            "total_return_pct": None,
            "xirr_pct": None,
            "cagr_pct": None,
            "max_drawdown_pct": None,
            "sharpe": None,
            "sortino": None,
            "snapshot_count": 0,
            "monthly_returns": [],
        }

    def frame(self):
        return pd.DataFrame(
            columns=["value", "gain", "position_count"],
            index=pd.DatetimeIndex([], name="date"),
        )

    def test_sentinel_connection_keeps_old_mock_contract(self):
        with patch("app.backend.portfolio_performance.save_user_daily_snapshot"), \
             patch("app.backend.portfolio_performance.user_snapshot_frame", return_value=self.frame()), \
             patch("app.backend.portfolio_performance.performance_metrics", return_value=self.metrics()), \
             patch("app.backend.portfolio_performance._comparison_frame", return_value=pd.DataFrame()), \
             patch("app.backend.portfolio_performance._benchmark_rows", return_value=[]), \
             patch("app.backend.portfolio_performance.decision_statistics") as decision_stats:
            result = build_portfolio_performance(object(), user_id=7)

        decision_stats.assert_not_called()
        stats = result["decision_statistics"]
        self.assertEqual(stats["scope"], "current-user")
        self.assertEqual(stats["user_id"], 7)
        self.assertEqual(stats["count"], 0)
        self.assertEqual(stats["rows"], [])

    def test_real_sqlite_connection_still_calls_private_statistics(self):
        conn = sqlite3.connect(":memory:")
        try:
            decisions = {
                "scope": "current-user",
                "user_id": 7,
                "count": 2,
                "positive": 1,
                "average_return": 3.5,
                "after_7": {"count": 2, "success_rate": 50.0},
                "after_30": {"count": 1, "success_rate": 100.0},
                "after_90": {"count": 0, "success_rate": 0.0},
                "best": [],
                "worst": [],
                "rows": [],
            }
            with patch("app.backend.portfolio_performance.save_user_daily_snapshot"), \
                 patch("app.backend.portfolio_performance.user_snapshot_frame", return_value=self.frame()), \
                 patch("app.backend.portfolio_performance.performance_metrics", return_value=self.metrics()), \
                 patch("app.backend.portfolio_performance._comparison_frame", return_value=pd.DataFrame()), \
                 patch("app.backend.portfolio_performance._benchmark_rows", return_value=[]), \
                 patch("app.backend.portfolio_performance.decision_statistics", return_value=decisions) as decision_stats:
                result = build_portfolio_performance(conn, user_id=7)

            decision_stats.assert_called_once_with(conn, user_id=7)
            self.assertEqual(result["decision_statistics"], decisions)
        finally:
            conn.close()


if __name__ == "__main__":
    unittest.main()
