from __future__ import annotations
from datetime import date
import sqlite3
import unittest
from unittest.mock import patch
import pandas as pd
from app.services.performance import BENCHMARKS, update_benchmarks_incremental

class BenchmarkGPWForwardHistoryRC1160cFix3Tests(unittest.TestCase):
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
            INSERT INTO user_portfolio_performance_snapshots(
                user_id,snapshot_time,snapshot_date,total_value_pln
            ) VALUES(1,'2026-08-16T12:00:00','2026-08-16',1000);
            """
        )
        self.conn.commit()

    def test_sp500_still_backfills(self):
        calls = []
        def fake_download(name, start_date, end_date=None):
            calls.append((name, start_date, end_date))
            return pd.Series([100.0], index=pd.to_datetime(["2026-08-14"]), name=name)
        with patch("app.services.performance.download_benchmark", side_effect=fake_download):
            update_benchmarks_incremental(self.conn, today=date(2026, 8, 17))
        sp = next(item for item in calls if item[0] == "S&P 500")
        self.assertLessEqual(sp[1], "2026-08-06")

    def test_gpw_initial_request_is_recent_forward_window(self):
        calls = []
        def fake_download(name, start_date, end_date=None):
            calls.append((name, start_date, end_date))
            return pd.Series([100.0], index=pd.to_datetime(["2026-08-14"]), name=name)
        with patch("app.services.performance.download_benchmark", side_effect=fake_download):
            update_benchmarks_incremental(self.conn, today=date(2026, 8, 17))
        for name in ("WIG", "WIG20", "mWIG40", "sWIG80"):
            call = next(item for item in calls if item[0] == name)
            self.assertGreaterEqual(call[1], "2026-08-14")

    def test_existing_gpw_history_uses_small_overlap(self):
        self.conn.execute(
            """INSERT INTO benchmark_history(
                benchmark_name,provider_ticker,price_date,close_price,updated_at
            ) VALUES('WIG20','WIG20.WA','2026-08-14',4000,'x')"""
        )
        self.conn.commit()
        calls = []
        def fake_download(name, start_date, end_date=None):
            calls.append((name, start_date, end_date))
            return pd.Series([4010.0], index=pd.to_datetime(["2026-08-14"]), name=name)
        with patch("app.services.performance.download_benchmark", side_effect=fake_download):
            update_benchmarks_incremental(self.conn, today=date(2026, 8, 17))
        wig20 = next(item for item in calls if item[0] == "WIG20")
        self.assertEqual(wig20[1], "2026-08-12")

    def test_no_stooq_fallback_remains(self):
        from pathlib import Path
        text = Path("app/services/performance.py").read_text(encoding="utf-8")
        self.assertNotIn("stooq_history", text)
        self.assertNotIn("STOOQ_BENCHMARKS", text)
        self.assertIn('if name == "S&P 500":', text)
        self.assertIn("forward-only", text)

    def test_all_benchmarks_still_defined(self):
        self.assertEqual(set(BENCHMARKS), {"WIG","WIG20","mWIG40","sWIG80","S&P 500"})

if __name__ == "__main__":
    unittest.main()
