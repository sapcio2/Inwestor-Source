from __future__ import annotations

from datetime import date
import sqlite3
import unittest
from unittest.mock import ANY, patch

import pandas as pd

from app.backend.portfolio_performance import build_portfolio_performance
from app.database.db import init_schema
from app.database.migrations import _ensure_multi_user_data_ownership
from app.services.performance import (
    performance_metrics,
    save_user_daily_snapshot,
    snapshot_frame,
    user_snapshot_frame,
)


class PrivatePerformanceHistoryRC1160bTests(unittest.TestCase):
    def setUp(self):
        self.conn = sqlite3.connect(":memory:", check_same_thread=False)
        self.conn.row_factory = sqlite3.Row
        init_schema(self.conn)
        _ensure_multi_user_data_ownership(self.conn)
        for uid in (1, 2):
            self.conn.execute(
                """INSERT OR IGNORE INTO auth_users(
                    id,username,display_name,password_hash,role,enabled,
                    must_change_password,created_at,updated_at,last_login_at
                ) VALUES(?,?,?,?,?,1,0,'','','')""",
                (uid, f"u{uid}", f"U{uid}", "x", "USER"),
            )
        self.conn.commit()

    @staticmethod
    def snapshot(day, value):
        return {
            "snapshot_time": f"{day}T12:00:00",
            "snapshot_date": day,
            "total_value": value,
            "total_gain": value - 1000,
            "position_count": 1,
            "accounts": [],
        }

    def test_two_users_can_have_snapshot_on_same_day(self):
        day = "2026-08-16"
        save_user_daily_snapshot(self.conn, user_id=1, snapshot=self.snapshot(day, 1000))
        save_user_daily_snapshot(self.conn, user_id=2, snapshot=self.snapshot(day, 2000))
        self.assertEqual(float(user_snapshot_frame(self.conn, user_id=1).iloc[0]["value"]), 1000)
        self.assertEqual(float(user_snapshot_frame(self.conn, user_id=2).iloc[0]["value"]), 2000)

    def test_same_user_same_day_is_upserted(self):
        day = "2026-08-16"
        first = save_user_daily_snapshot(self.conn, user_id=1, snapshot=self.snapshot(day, 1000))
        second = save_user_daily_snapshot(self.conn, user_id=1, snapshot=self.snapshot(day, 1250))
        self.assertEqual(first, second)
        frame = user_snapshot_frame(self.conn, user_id=1)
        self.assertEqual(len(frame), 1)
        self.assertEqual(float(frame.iloc[0]["value"]), 1250)

    def test_legacy_desktop_history_remains_separate(self):
        self.conn.execute(
            """INSERT INTO portfolio_performance_snapshots(
                snapshot_time,snapshot_date,total_value_pln,total_gain_pln,
                position_count,accounts_json
            ) VALUES('2026-08-15T12:00:00','2026-08-15',9999,0,1,'[]')"""
        )
        save_user_daily_snapshot(
            self.conn, user_id=2,
            snapshot=self.snapshot("2026-08-16", 2000),
        )
        self.assertEqual(float(snapshot_frame(self.conn).iloc[0]["value"]), 9999)
        self.assertEqual(float(user_snapshot_frame(self.conn, user_id=2).iloc[0]["value"]), 2000)

    def test_performance_metrics_reads_private_history_for_user(self):
        save_user_daily_snapshot(
            self.conn, user_id=2,
            snapshot=self.snapshot("2026-07-01", 1000),
        )
        save_user_daily_snapshot(
            self.conn, user_id=2,
            snapshot=self.snapshot("2026-08-16", 1100),
        )
        current = self.snapshot(date.today().isoformat(), 1100)
        with patch(
            "app.services.performance.current_portfolio_snapshot",
            return_value=current,
        ), patch(
            "app.services.performance.cash_flows_pln",
            return_value=[],
        ):
            result = performance_metrics(self.conn, user_id=2)
        self.assertEqual(result["snapshot_count"], 2)
        self.assertAlmostEqual(result["total_return_pct"], 10.0, places=2)
        self.assertIsNotNone(result["cagr_pct"])

    def test_backend_saves_and_returns_private_history(self):
        frame = pd.DataFrame(
            {
                "value": [1000.0, 1100.0],
                "gain": [0.0, 100.0],
                "position_count": [1, 1],
            },
            index=pd.to_datetime(["2026-08-15", "2026-08-16"]),
        )
        metrics = {
            "current_value": 1100.0,
            "total_return_pct": 10.0,
            "xirr_pct": None,
            "cagr_pct": None,
            "max_drawdown_pct": 0.0,
            "sharpe": 1.0,
            "sortino": None,
            "snapshot_count": 2,
            "monthly_returns": [],
        }
        with patch(
            "app.backend.portfolio_performance.save_user_daily_snapshot"
        ) as save, patch(
            "app.backend.portfolio_performance.user_snapshot_frame",
            return_value=frame,
        ), patch(
            "app.backend.portfolio_performance.performance_metrics",
            return_value=metrics,
        ), patch(
            "app.backend.portfolio_performance._comparison_frame",
            return_value=pd.DataFrame(),
        ) as comparison_frame, patch(
            "app.backend.portfolio_performance._benchmark_rows",
            return_value=[],
        ):
            result = build_portfolio_performance(object(), user_id=7)
        save.assert_called_once_with(ANY, user_id=7)
        comparison_frame.assert_called_once_with(ANY, frame)
        self.assertEqual(result["comparison"], [])
        self.assertTrue(result["history_is_private"])
        self.assertEqual(len(result["history"]), 2)
        self.assertEqual(result["history"][0]["date"], "2026-08-15")

    def test_schema_contract(self):
        # Lazy creation is part of the runtime compatibility contract.
        save_user_daily_snapshot(
            self.conn, user_id=1,
            snapshot=self.snapshot("2026-08-16", 1000),
        )
        row = self.conn.execute(
            "SELECT sql FROM sqlite_master "
            "WHERE type='table' AND name='user_portfolio_performance_snapshots'"
        ).fetchone()
        self.assertIsNotNone(row)
        sql = str(row["sql"]).replace(" ", "").lower()
        self.assertIn("unique(user_id,snapshot_date)", sql)
        self.assertIn("foreignkey(user_id)", sql)


if __name__ == "__main__":
    unittest.main()
