from __future__ import annotations

import unittest

from app.backend.user_dashboard_scope import scope_dashboard_snapshot


class AIEmptyUserHardIsolationRC1140cFix7Tests(unittest.TestCase):
    def test_nested_admin_decisions_are_removed_for_empty_user(self):
        snapshot = {
            "ranking": {
                "items": [
                    {"ticker": "GPP", "decision": "HOLD"},
                    {"ticker": "PZU", "decision": "SELL"},
                ],
                "top_pick": {"ticker": "OPM", "action": "BUY"},
            },
            "recommendation": {
                "ticker": "1AT",
                "action": "REDUCE",
                "title": "Reduce 1AT",
                "reason": "Admin portfolio",
            },
            "action_recommendation": {"ticker": "1AT", "action": "REDUCE"},
            "decision_items": [{"ticker": "SNT"}],
            "decisions": [{"ticker": "PZU"}],
            "events": [{"ticker": "GPP"}],
            "purchase_plan": {
                "items": [{"ticker": "OPM"}],
                "available_cash": 5000,
            },
            "ai_advisor": {
                "best_opportunity": {"ticker": "OPM"},
                "portfolio_priority": {"ticker": "1AT"},
            },
            "market_context": {"regime": {"regime": "HEALTHY_BULL"}},
        }
        portfolio = {
            "summary": {
                "position_count": 0,
                "value_pln": 0.0,
                "available_cash_pln": 0.0,
                "total_cash_pln": 0.0,
                "reserved_cash_pln": 0.0,
                "net_worth_pln": 0.0,
            },
            "positions": [],
        }
        health = {
            "portfolio_value_pln": 0.0,
            "position_count": 0,
            "ranking": [],
            "top_risk_flags": [],
        }

        result = scope_dashboard_snapshot(
            snapshot,
            portfolio=portfolio,
            financial_health=health,
        )

        self.assertEqual(result["ranking"]["items"], [])
        self.assertEqual(result["ranking"]["top_pick"]["ticker"], "")
        self.assertIsNone(result["recommendation"])
        self.assertIsNone(result["action_recommendation"])
        self.assertEqual(result["decision_items"], [])
        self.assertEqual(result["decisions"], [])
        self.assertEqual(result["events"], [])
        self.assertEqual(result["purchase_plan"]["items"], [])
        self.assertEqual(result["purchase_plan"]["available_cash"], 0)
        self.assertIsNone(result["ai_advisor"])
        self.assertEqual(
            result["market_context"],
            {"regime": {"regime": "HEALTHY_BULL"}},
        )

    def test_non_empty_user_recursively_drops_foreign_tickers(self):
        snapshot = {
            "ranking": {
                "items": [
                    {"ticker": "AAA"},
                    {"ticker": "ADMIN"},
                ],
                "top_pick": {"ticker": "ADMIN"},
            },
            "decision_items": [{"ticker": "AAA"}, {"ticker": "ADMIN"}],
            "ai_advisor": {
                "items": [{"ticker": "AAA"}, {"ticker": "ADMIN"}],
            },
        }
        portfolio = {
            "summary": {"position_count": 1},
            "positions": [{"ticker": "AAA", "value_pln": 1000.0}],
        }

        result = scope_dashboard_snapshot(snapshot, portfolio=portfolio)

        self.assertEqual(result["ranking"]["items"], [{"ticker": "AAA"}])
        self.assertNotIn("top_pick", result["ranking"])
        self.assertEqual(result["decision_items"], [{"ticker": "AAA"}])
        self.assertEqual(result["ai_advisor"]["items"], [{"ticker": "AAA"}])


if __name__ == "__main__":
    unittest.main()
