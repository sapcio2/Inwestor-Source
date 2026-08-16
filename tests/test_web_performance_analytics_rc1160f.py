from pathlib import Path
import unittest
from unittest.mock import patch

import pandas as pd

from app.backend.portfolio_performance import build_portfolio_performance


class WebPerformanceAnalyticsRC1160fTests(unittest.TestCase):
    def test_backend_exposes_monthly_and_benchmark_summaries(self):
        frame = pd.DataFrame(
            {"value": [1000.0, 1120.0], "gain": [0.0, 120.0], "position_count": [1, 1]},
            index=pd.to_datetime(["2026-07-01", "2026-08-16"]),
        )
        metrics = {
            "current_value": 1120.0,
            "total_return_pct": 12.0,
            "xirr_pct": None,
            "cagr_pct": None,
            "max_drawdown_pct": -2.0,
            "volatility_pct": 15.0,
            "sharpe": 1.0,
            "sortino": 1.2,
            "best_month_pct": 6.0,
            "worst_month_pct": -2.0,
            "snapshot_count": 2,
            "monthly_returns": [
                {"month": "2026-07", "return_pct": -2.0},
                {"month": "2026-08", "return_pct": 6.0},
            ],
        }
        comparison = pd.DataFrame(
            {
                "Portfel": [100.0, 112.0],
                "WIG": [100.0, 108.0],
                "S&P 500": [100.0, 105.0],
            },
            index=pd.to_datetime(["2026-07-01", "2026-08-16"]),
        )

        with patch("app.backend.portfolio_performance.save_user_daily_snapshot"), \
             patch("app.backend.portfolio_performance.user_snapshot_frame", return_value=frame), \
             patch("app.backend.portfolio_performance.performance_metrics", return_value=metrics), \
             patch("app.backend.portfolio_performance._comparison_frame", return_value=comparison):
            report = build_portfolio_performance(object(), user_id=7)

        self.assertEqual(report["monthly_summary"]["count"], 2)
        self.assertEqual(report["monthly_summary"]["positive_count"], 1)
        self.assertAlmostEqual(report["monthly_summary"]["positive_rate_pct"], 50.0)
        self.assertAlmostEqual(report["monthly_summary"]["average_return_pct"], 2.0)
        self.assertEqual(report["monthly_summary"]["latest_month"], "2026-08")
        self.assertAlmostEqual(report["monthly_summary"]["latest_return_pct"], 6.0)

        summary = report["benchmark_summary"]
        self.assertEqual(summary["available_count"], 2)
        self.assertAlmostEqual(summary["portfolio_return_pct"], 12.0)
        self.assertEqual(summary["best_benchmark"], "WIG")
        self.assertAlmostEqual(summary["best_benchmark_return_pct"], 8.0)
        self.assertAlmostEqual(summary["best_portfolio_advantage_pp"], 7.0)

    def test_web_contract_contains_analytics_blocks_and_portfolio_column(self):
        html = Path("app/frontend/index.html").read_text(encoding="utf-8")
        js = Path("app/frontend/portfolio_performance.js").read_text(encoding="utf-8")

        for marker in (
            "portfolio-monthly-count",
            "portfolio-monthly-positive",
            "portfolio-monthly-average",
            "portfolio-monthly-latest",
            "portfolio-benchmark-count",
            "portfolio-benchmark-portfolio-return",
            "portfolio-benchmark-best",
            "portfolio-benchmark-advantage",
        ):
            self.assertIn(marker, html)
            self.assertIn(marker, js)

        self.assertIn("Portfel %", html)
        self.assertIn("Benchmark %", html)
        self.assertIn("row.portfolio_return_pct", js)

    def test_change_reuses_existing_performance_service(self):
        backend = Path("app/backend/portfolio_performance.py").read_text(encoding="utf-8")
        self.assertIn("benchmark_rows = _benchmark_rows(comparison)", backend)
        self.assertIn('"monthly_summary": monthly_summary', backend)
        self.assertIn('"benchmark_summary": benchmark_summary', backend)


if __name__ == "__main__":
    unittest.main()
