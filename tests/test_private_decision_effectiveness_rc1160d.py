from __future__ import annotations

import sqlite3
import unittest
from pathlib import Path
from unittest.mock import ANY, patch

import pandas as pd

from app.backend.portfolio_performance import build_portfolio_performance
from app.services import performance


class PrivateDecisionEffectivenessRC1160dTests(unittest.TestCase):
    def setUp(self):
        self.conn = sqlite3.connect(":memory:")
        self.conn.row_factory = sqlite3.Row
        self.conn.executescript(
            """
            CREATE TABLE users(id INTEGER PRIMARY KEY, username TEXT, role TEXT);
            CREATE TABLE investor_decisions(id INTEGER PRIMARY KEY, ticker TEXT);
            INSERT INTO users(id,username,role) VALUES
                (1,'admin','admin'),(2,'user','user');
            INSERT INTO investor_decisions(id,ticker) VALUES
                (10,'AAA'),(20,'BBB');
            CREATE TABLE investor_decision_owners(
                decision_id INTEGER PRIMARY KEY,
                user_id INTEGER NOT NULL
            );
            INSERT INTO investor_decision_owners(decision_id,user_id)
            VALUES(10,1),(20,2);
            """
        )
        self.conn.commit()

    def tearDown(self):
        self.conn.close()

    def test_legacy_desktop_contract_is_preserved(self):
        with patch.object(
            performance,
            "_decision_statistics_legacy",
            return_value={"count": 9, "rows": []},
        ) as legacy:
            result = performance.decision_statistics(self.conn)
        legacy.assert_called_once_with(self.conn)
        self.assertEqual(result["count"], 9)

    def test_two_users_receive_different_private_decisions(self):
        def fake_legacy(connection):
            rows = connection.execute(
                "SELECT id,ticker FROM investor_decisions ORDER BY id"
            ).fetchall()
            return {
                "count": len(rows),
                "rows": [dict(row) for row in rows],
                "average_return": 0.0,
                "after_7": {"success_rate": 0.0},
                "after_30": {"success_rate": 0.0},
                "after_90": {"success_rate": 0.0},
            }

        with patch.object(
            performance,
            "_decision_statistics_legacy",
            side_effect=fake_legacy,
        ):
            admin = performance.decision_statistics(self.conn, user_id=1)
            user = performance.decision_statistics(self.conn, user_id=2)

        self.assertEqual([r["ticker"] for r in admin["rows"]], ["AAA"])
        self.assertEqual([r["ticker"] for r in user["rows"]], ["BBB"])

    def test_unowned_legacy_decisions_are_admin_owned(self):
        self.conn.execute(
            "INSERT INTO investor_decisions(id,ticker) VALUES(30,'LEGACY')"
        )
        self.conn.commit()

        def fake_legacy(connection):
            rows = connection.execute(
                "SELECT ticker FROM investor_decisions ORDER BY id"
            ).fetchall()
            return {
                "count": len(rows),
                "rows": [dict(row) for row in rows],
                "average_return": 0.0,
                "after_7": {"success_rate": 0.0},
                "after_30": {"success_rate": 0.0},
                "after_90": {"success_rate": 0.0},
            }

        with patch.object(
            performance,
            "_decision_statistics_legacy",
            side_effect=fake_legacy,
        ):
            admin = performance.decision_statistics(self.conn, user_id=1)
            user = performance.decision_statistics(self.conn, user_id=2)

        self.assertIn("LEGACY", [r["ticker"] for r in admin["rows"]])
        self.assertNotIn("LEGACY", [r["ticker"] for r in user["rows"]])

    def test_backend_requests_current_user_decision_statistics(self):
        frame = pd.DataFrame(
            columns=["value", "gain", "position_count"],
            index=pd.DatetimeIndex([], name="date"),
        )
        metrics = {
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
        decisions = {
            "count": 0,
            "average_return": 0.0,
            "after_7": {"success_rate": 0.0},
            "after_30": {"success_rate": 0.0},
            "after_90": {"success_rate": 0.0},
            "rows": [],
            "scope": "current-user",
        }

        with patch(
            "app.backend.portfolio_performance.save_user_daily_snapshot"
        ), patch(
            "app.backend.portfolio_performance.user_snapshot_frame",
            return_value=frame,
        ), patch(
            "app.backend.portfolio_performance.performance_metrics",
            return_value=metrics,
        ), patch(
            "app.backend.portfolio_performance._comparison_frame",
            return_value=pd.DataFrame(),
        ), patch(
            "app.backend.portfolio_performance._benchmark_rows",
            return_value=[],
        ), patch(
            "app.backend.portfolio_performance.decision_statistics",
            return_value=decisions,
        ) as decision_stats:
            connection = sqlite3.connect(":memory:")
            try:
                result = build_portfolio_performance(connection, user_id=7)
                decision_stats.assert_called_once_with(connection, user_id=7)
                self.assertEqual(result["decision_statistics"], decisions)
            finally:
                connection.close()

    def test_frontend_private_decision_ui(self):
        index = Path("app/frontend/index.html").read_text(encoding="utf-8")
        module = Path("app/frontend/portfolio_performance.js").read_text(
            encoding="utf-8"
        )
        self.assertNotIn(
            "Skuteczność decyzji będzie podłączona w kolejnym kroku.",
            index,
        )
        for value in (
            "portfolio-decision-count",
            "portfolio-decision-average",
            "portfolio-decision-seven",
            "portfolio-decision-thirty",
            "portfolio-decision-ninety",
            "portfolio-performance-decisions-body",
        ):
            self.assertIn(value, index)
        self.assertIn("renderDecisions()", module)
        self.assertIn("this.renderDecisions();", module)
        self.assertIn("Brak ocenionych prywatnych decyzji", module)


if __name__ == "__main__":
    unittest.main()
