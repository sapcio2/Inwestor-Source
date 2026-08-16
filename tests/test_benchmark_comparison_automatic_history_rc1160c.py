from __future__ import annotations

from datetime import date
import sqlite3
import unittest
from unittest.mock import patch

import pandas as pd

from app.backend.portfolio_performance import _benchmark_rows, _comparison_rows
from app.services.performance import BENCHMARKS, normalized_comparison, update_benchmarks_incremental


class BenchmarkComparisonAutomaticHistoryRC1160cTests(unittest.TestCase):
    def setUp(self):
        self.conn = sqlite3.connect(":memory:")
        self.conn.row_factory = sqlite3.Row
        self.conn.executescript(
            """
            CREATE TABLE benchmark_history(
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                benchmark_name TEXT NOT NULL,
                provider_ticker TEXT NOT NULL,
                price_date TEXT NOT NULL,
                close_price REAL NOT NULL,
                updated_at TEXT NOT NULL,
                UNIQUE(benchmark_name,price_date)
            );
            CREATE TABLE user_portfolio_performance_snapshots(
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                snapshot_time TEXT NOT NULL,
                snapshot_date TEXT NOT NULL,
                total_value_pln REAL NOT NULL,
                total_gain_pln REAL NOT NULL DEFAULT 0,
                position_count INTEGER NOT NULL DEFAULT 0,
                accounts_json TEXT NOT NULL DEFAULT '[]',
                UNIQUE(user_id,snapshot_date)
            );
            """
        )
        self.conn.execute(
            """INSERT INTO user_portfolio_performance_snapshots(
                user_id,snapshot_time,snapshot_date,total_value_pln
            ) VALUES(1,'2026-08-16T12:00:00','2026-08-16',1000)"""
        )
        self.conn.commit()

    def test_incremental_update_downloads_all_benchmarks_from_buffer(self):
        calls = []
        def fake_download(name, start_date, end_date=None):
            calls.append((name, start_date, end_date))
            return pd.Series([100.0, 101.0], index=pd.to_datetime(["2026-08-14", "2026-08-17"]), name=name)
        with patch("app.services.performance.download_benchmark", side_effect=fake_download):
            result = update_benchmarks_incremental(self.conn, today=date(2026, 8, 17))
        self.assertEqual(set(name for name, _, _ in calls), set(BENCHMARKS))
        self.assertEqual(result["status"], "ok")
        self.assertEqual(result["benchmarks"], len(BENCHMARKS))
        count = self.conn.execute("SELECT COUNT(*) AS n FROM benchmark_history").fetchone()["n"]
        self.assertEqual(count, len(BENCHMARKS) * 2)

    def test_normalized_comparison_does_not_backfill_future_benchmark(self):
        portfolio = pd.DataFrame({"value": [1000.0, 1050.0]}, index=pd.to_datetime(["2026-08-16", "2026-08-17"]))
        benchmark = pd.Series([200.0], index=pd.to_datetime(["2026-08-17"]), name="WIG")
        result = normalized_comparison(portfolio, {"WIG": benchmark})
        self.assertTrue(pd.isna(result.loc[pd.Timestamp("2026-08-16"), "WIG"]))
        self.assertAlmostEqual(result.loc[pd.Timestamp("2026-08-17"), "WIG"], 100.0)

    def test_backend_comparison_reports_outperformance(self):
        comparison = pd.DataFrame({"Portfel": [100.0, 110.0], "WIG": [100.0, 105.0]}, index=pd.to_datetime(["2026-08-16", "2026-08-17"]))
        rows = _comparison_rows(comparison)
        benchmarks = _benchmark_rows(comparison)
        self.assertEqual(rows[0]["Portfel"], 100.0)
        self.assertEqual(benchmarks[0]["name"], "WIG")
        self.assertAlmostEqual(benchmarks[0]["difference_pp"], 5.0)
        self.assertTrue(benchmarks[0]["outperformed"])

    def test_automation_source_wraps_full_update_with_benchmarks(self):
        from pathlib import Path
        text = Path("app/services/automation.py").read_text(encoding="utf-8")
        self.assertIn("_run_full_update_without_benchmarks", text)
        self.assertIn("update_benchmarks_incremental(connection)", text)
        self.assertIn('"benchmark_update"', text)


if __name__ == "__main__":
    unittest.main()
