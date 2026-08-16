from __future__ import annotations

import unittest
from pathlib import Path
from unittest.mock import ANY, patch

import pandas as pd

from app.backend.portfolio_performance import build_portfolio_performance


class WebPortfolioPerformanceFoundationRC1160aTests(unittest.TestCase):
    def test_backend_uses_current_user_performance_scope(self):
        expected = {
            "current_value": 123456.0,
            "total_return_pct": 4.5,
            "xirr_pct": None,
            "cagr_pct": None,
            "max_drawdown_pct": None,
            "sharpe": None,
            "sortino": None,
            "snapshot_count": 0,
            "monthly_returns": [],
        }
        frame = pd.DataFrame(
            columns=["value", "gain", "position_count"],
            index=pd.DatetimeIndex([], name="date"),
        )

        with patch(
            "app.backend.portfolio_performance.save_user_daily_snapshot"
        ) as save_snapshot, patch(
            "app.backend.portfolio_performance.user_snapshot_frame",
            return_value=frame,
        ) as snapshot_frame, patch(
            "app.backend.portfolio_performance.performance_metrics",
            return_value=expected,
        ) as mocked, patch(
            "app.backend.portfolio_performance._benchmark_rows",
            return_value=[],
        ):
            result = build_portfolio_performance(object(), user_id=7)

        save_snapshot.assert_called_once_with(ANY, user_id=7)
        snapshot_frame.assert_called_once_with(ANY, user_id=7)
        mocked.assert_called_once_with(ANY, frame=frame, user_id=7)
        self.assertEqual(result["scope"], "current-user")
        self.assertTrue(result["history_is_private"])
        self.assertEqual(result["metrics"]["current_value"], 123456.0)
        self.assertEqual(result["history"], [])
        self.assertEqual(result["benchmark_returns"], [])

    def test_route_is_authenticated_and_current_user_scoped(self):
        route = Path("app/backend/routes/portfolio.py").read_text(encoding="utf-8")
        self.assertIn('"/portfolio/performance"', route)
        self.assertIn('operation_id="portfolio.performance"', route)
        self.assertIn('user_id=int(identity.user["id"])', route)
        self.assertIn("api.portfolio_performance(", route)

    def test_runtime_contract_is_exposed(self):
        deps = Path("app/backend/dependencies.py").read_text(encoding="utf-8")
        internal = Path("app/api/internal.py").read_text(encoding="utf-8")
        self.assertIn("def portfolio_performance(", deps)
        self.assertIn("def portfolio_performance(", internal)
        self.assertIn("build_portfolio_performance(", internal)

    def test_portfolio_has_internal_subview_not_new_main_tab(self):
        index = Path("app/frontend/index.html").read_text(encoding="utf-8")
        self.assertIn('data-portfolio-subview="portfolio"', index)
        self.assertIn('data-portfolio-subview="performance"', index)
        self.assertIn("portfolio-performance-panel", index)
        self.assertNotIn('data-view-target="performance-view"', index)

    def test_frontend_exposes_desktop_metric_names(self):
        index = Path("app/frontend/index.html").read_text(encoding="utf-8")
        for label in (
            "Wartość", "XIRR", "CAGR", "Max obsunięcie",
            "Sharpe", "Sortino", "Dni historii",
            "Miesięczne", "Benchmarki", "Skuteczność decyzji",
        ):
            self.assertIn(label, index)

    def test_frontend_is_loaded_as_module(self):
        index = Path("app/frontend/index.html").read_text(encoding="utf-8")
        module = Path("app/frontend/portfolio_performance.js").read_text(encoding="utf-8")
        self.assertIn("portfolio_performance.js", index)
        self.assertIn('fetch("/api/v1/portfolio/performance"', module)
        self.assertIn("show-performance", module)


if __name__ == "__main__":
    unittest.main()
