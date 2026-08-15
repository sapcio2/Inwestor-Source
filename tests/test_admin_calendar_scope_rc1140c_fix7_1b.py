from __future__ import annotations

import sqlite3
import unittest

from app.api.internal import InwestorAPI


class AdminCalendarScopeRC1140cFix71bTests(unittest.TestCase):
    def test_scope_contract_keeps_foreign_events_filtered_for_normal_user(self):
        from app.backend.user_dashboard_scope import scope_dashboard_snapshot

        snapshot = {
            "summary": {"position_count": 1},
            "positions": [{"ticker": "AAA"}],
            "events": [{"ticker": "AAA"}, {"ticker": "ADMIN"}],
            "portfolio_health": {"score": 77},
        }
        portfolio = {
            "summary": {"position_count": 1, "value_pln": 100.0},
            "positions": [{"ticker": "AAA", "value_pln": 100.0}],
        }
        result = scope_dashboard_snapshot(
            snapshot,
            portfolio=portfolio,
            financial_health={"position_count": 1},
        )
        self.assertEqual([x["ticker"] for x in result["events"]], ["AAA"])
        self.assertEqual(result["portfolio_health"], {"score": 77})

    def test_source_restores_events_only_for_admin(self):
        from pathlib import Path
        text = Path("app/api/internal.py").read_text(encoding="utf-8")
        self.assertIn('if role == "ADMIN":', text)
        self.assertIn('scoped["events"] = snapshot.get("events") or []', text)


if __name__ == "__main__":
    unittest.main()
