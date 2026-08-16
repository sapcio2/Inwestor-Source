from pathlib import Path
import unittest

import pandas as pd

from app.backend.portfolio_performance import (
    _benchmark_rows,
    _relative_benchmark_metrics,
)


class RelativeBenchmarkAnalyticsRC1160gTests(unittest.TestCase):
    def comparison(self):
        return pd.DataFrame(
            {
                "Portfel": [100.0, 101.5, 100.8, 103.2, 104.5, 103.7],
                "WIG": [100.0, 100.8, 100.5, 101.7, 102.1, 101.9],
            },
            index=pd.to_datetime(
                [
                    "2026-08-10",
                    "2026-08-11",
                    "2026-08-12",
                    "2026-08-13",
                    "2026-08-14",
                    "2026-08-17",
                ]
            ),
        )

    def test_relative_metrics_are_derived_from_aligned_daily_returns(self):
        result = _relative_benchmark_metrics(self.comparison(), "WIG")
        self.assertEqual(result["relative_observation_count"], 5)
        self.assertIsNotNone(result["tracking_error_pct"])
        self.assertGreater(result["tracking_error_pct"], 0.0)
        self.assertIsNotNone(result["information_ratio"])
        self.assertIsNotNone(result["beta"])
        self.assertIsNotNone(result["correlation"])
        self.assertGreaterEqual(result["correlation"], -1.0)
        self.assertLessEqual(result["correlation"], 1.0)

    def test_short_history_reports_insufficient_relative_metrics(self):
        frame = pd.DataFrame(
            {"Portfel": [100.0, 101.0], "WIG": [100.0, 100.5]},
            index=pd.to_datetime(["2026-08-10", "2026-08-11"]),
        )
        result = _relative_benchmark_metrics(frame, "WIG")
        self.assertEqual(result["relative_observation_count"], 1)
        self.assertIsNone(result["tracking_error_pct"])
        self.assertIsNone(result["information_ratio"])
        self.assertIsNone(result["beta"])
        self.assertIsNone(result["correlation"])

    def test_benchmark_rows_expose_relative_analytics(self):
        rows = _benchmark_rows(self.comparison())
        self.assertEqual(len(rows), 1)
        row = rows[0]
        self.assertEqual(row["name"], "WIG")
        for key in (
            "tracking_error_pct",
            "information_ratio",
            "beta",
            "correlation",
            "relative_observation_count",
        ):
            self.assertIn(key, row)

    def test_web_contract_exposes_four_relative_columns(self):
        html = Path("app/frontend/index.html").read_text(encoding="utf-8")
        js = Path("app/frontend/portfolio_performance.js").read_text(encoding="utf-8")
        for label in ("Tracking Error", "Information Ratio", "Beta", "Korelacja"):
            self.assertIn(label, html)
        for key in (
            "row.tracking_error_pct",
            "row.information_ratio",
            "row.beta",
            "row.correlation",
        ):
            self.assertIn(key, js)
        self.assertIn('colspan="8"', html)
        self.assertIn('colspan="8"', js)


if __name__ == "__main__":
    unittest.main()
