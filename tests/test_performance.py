from __future__ import annotations

from datetime import date, timedelta
import sqlite3
import unittest

from app.database.db import init_schema
from app.services.performance import (
    performance_metrics,
    save_daily_snapshot,
    snapshot_frame,
    xirr,
)


class PerformanceTests(unittest.TestCase):
    def setUp(self):
        self.conn = sqlite3.connect(":memory:")
        self.conn.row_factory = sqlite3.Row
        init_schema(self.conn)

    def tearDown(self):
        self.conn.close()

    def test_snapshot_upsert(self):
        snapshot = {
            "snapshot_time": "2026-01-01T12:00:00",
            "snapshot_date": "2026-01-01",
            "total_value": 10000,
            "total_gain": 500,
            "position_count": 2,
            "accounts": [],
        }
        save_daily_snapshot(self.conn, snapshot)
        snapshot["total_value"] = 10100
        save_daily_snapshot(self.conn, snapshot)
        frame = snapshot_frame(self.conn)
        self.assertEqual(len(frame), 1)
        self.assertEqual(frame.iloc[0]["value"], 10100)

    def test_xirr(self):
        start = date(2025, 1, 1)
        flows = [
            (start, -1000),
            (start + timedelta(days=365), 1100),
        ]
        result = xirr(flows)
        self.assertIsNotNone(result)
        self.assertAlmostEqual(result, 0.10, places=3)

    def test_metrics_with_two_snapshots(self):
        for day, value in (("2026-01-01", 10000), ("2026-02-01", 10500)):
            save_daily_snapshot(
                self.conn,
                {
                    "snapshot_time": day + "T12:00:00",
                    "snapshot_date": day,
                    "total_value": value,
                    "total_gain": value - 10000,
                    "position_count": 2,
                    "accounts": [],
                },
            )
        metrics = performance_metrics(self.conn, snapshot_frame(self.conn))
        self.assertAlmostEqual(metrics["total_return_pct"], 5.0, places=2)
        self.assertEqual(metrics["snapshot_count"], 2)


if __name__ == "__main__":
    unittest.main()
