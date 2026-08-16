from pathlib import Path
import unittest
from unittest.mock import patch

import pandas as pd

from app.backend.portfolio_performance import build_portfolio_performance


class AdvancedPerformanceRiskMetricsRC1160eTests(unittest.TestCase):
    def test_backend_exposes_advanced_metrics_for_current_user(self):
        metrics = {
            "current_value": 123456.0, "total_return_pct": 12.5, "xirr_pct": 10.0,
            "cagr_pct": 9.0, "max_drawdown_pct": -8.25, "volatility_pct": 17.4,
            "sharpe": 0.81, "sortino": 1.17, "best_month_pct": 6.4,
            "worst_month_pct": -4.9, "snapshot_count": 42, "monthly_returns": [],
        }
        with patch("app.backend.portfolio_performance.save_user_daily_snapshot"), \
             patch("app.backend.portfolio_performance.user_snapshot_frame") as frame, \
             patch("app.backend.portfolio_performance.performance_metrics", return_value=metrics), \
             patch("app.backend.portfolio_performance._comparison_frame") as comparison:
            frame.return_value = pd.DataFrame(
                columns=["value", "gain", "position_count"],
                index=pd.DatetimeIndex([], name="date"),
            )
            comparison.return_value = pd.DataFrame()
            report = build_portfolio_performance(object(), user_id=77)
        self.assertEqual(report["scope"], "current-user")
        self.assertTrue(report["history_is_private"])
        self.assertEqual(report["metrics"]["volatility_pct"], 17.4)
        self.assertEqual(report["metrics"]["best_month_pct"], 6.4)
        self.assertEqual(report["metrics"]["worst_month_pct"], -4.9)

    def test_web_contract_has_advanced_metric_cards(self):
        html = Path("app/frontend/index.html").read_text()
        js = Path("app/frontend/portfolio_performance.js").read_text()
        for marker in (
            "portfolio-performance-volatility", "portfolio-performance-best-month",
            "portfolio-performance-worst-month", "portfolio-performance-drawdown-note",
            "portfolio-performance-sharpe-note", "portfolio-performance-sortino-note",
        ):
            self.assertIn(marker, html)
        for key in ("volatility_pct", "best_month_pct", "worst_month_pct"):
            self.assertIn(key, js)

    def test_existing_service_already_calculates_metrics(self):
        service = Path("app/services/performance.py").read_text()
        for key in ('"volatility_pct"', '"best_month_pct"', '"worst_month_pct"'):
            self.assertIn(key, service)


if __name__ == "__main__":
    unittest.main()
