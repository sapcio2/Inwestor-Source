from __future__ import annotations

import unittest

from app.backend.user_dashboard_scope import scope_dashboard_snapshot


class DashboardPortfolioPriorityHardIsolationRC1140fFix1Tests(unittest.TestCase):
    def test_empty_user_does_not_inherit_legacy_portfolio_priority_text(self):
        snapshot = {
            "summary": {"position_count": 12, "portfolio_value": 250000.0, "portfolio_score": 63},
            "positions": [{"ticker": "1AT", "value_pln": 10000.0}],
            "ranking": {
                "portfolio_priority": "Przeanalizuj możliwość redukcji pozycji 1AT.",
                "priority_type": "REDUCE",
                "reason": "1AT ma najniższą ocenę w portfelu.",
                "items": [{"ticker": "1AT", "score": 31}],
            },
            "purchase_plan": {
                "portfolio_priority": "Przeanalizuj możliwość redukcji pozycji 1AT.",
                "reason": "1AT wymaga redukcji.",
                "next_action": "Zmniejsz 1AT.",
                "available_cash": 5000.0,
                "items": [{"ticker": "1AT"}],
            },
            "recommendation": {
                "ticker": "1AT",
                "priority_type": "REDUCE",
                "reason": "Przeanalizuj możliwość redukcji pozycji 1AT.",
                "next_action": "Przeanalizuj utrzymanie lub redukcję 1AT.",
            },
            "action_recommendation": {"ticker": "1AT", "action": "REDUCE", "reason": "1AT"},
            "decision_items": [{"ticker": "1AT"}],
            "decisions": [{"ticker": "1AT"}],
            "events": [{"ticker": "1AT"}],
            "ai_advisor": {"portfolio_priority": {"ticker": "1AT", "reason": "Redukuj 1AT"}},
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
        health = {"portfolio_value_pln": 0.0, "position_count": 0, "ranking": [], "top_risk_flags": []}

        result = scope_dashboard_snapshot(snapshot, portfolio=portfolio, financial_health=health)

        self.assertEqual(result["positions"], [])
        self.assertIsNone(result["recommendation"])
        self.assertIsNone(result["action_recommendation"])
        self.assertIsNone(result["ai_advisor"])
        self.assertEqual(result["decision_items"], [])
        self.assertEqual(result["decisions"], [])
        self.assertEqual(result["events"], [])
        self.assertEqual(result["ranking"]["items"], [])
        self.assertEqual(result["ranking"]["portfolio_priority"], "")
        self.assertEqual(result["ranking"]["priority_type"], "")
        self.assertEqual(result["ranking"]["reason"], "")
        self.assertEqual(result["purchase_plan"]["items"], [])
        self.assertEqual(result["purchase_plan"]["portfolio_priority"], "")
        self.assertEqual(result["purchase_plan"]["reason"], "")
        self.assertEqual(result["purchase_plan"]["next_action"], "")
        self.assertEqual(result["purchase_plan"]["available_cash"], 0)
        self.assertEqual(result["market_context"], {"regime": {"regime": "HEALTHY_BULL"}})
        self.assertNotIn("1AT", repr(result))

    def test_empty_private_structure_keeps_labels_but_clears_private_text(self):
        snapshot = {
            "ranking": {
                "label": "Ranking portfela",
                "portfolio_priority": "Przeanalizuj możliwość redukcji pozycji 1AT.",
                "reason": "1AT",
                "priority_type": "REDUCE",
            },
            "purchase_plan": {"label": "Plan zakupów", "summary": "Admin portfolio summary"},
        }
        portfolio = {"summary": {"position_count": 0}, "positions": []}
        result = scope_dashboard_snapshot(snapshot, portfolio=portfolio)
        self.assertEqual(result["ranking"]["label"], "Ranking portfela")
        self.assertEqual(result["ranking"]["portfolio_priority"], "")
        self.assertEqual(result["ranking"]["reason"], "")
        self.assertEqual(result["ranking"]["priority_type"], "")
        self.assertEqual(result["purchase_plan"]["label"], "Plan zakupów")
        self.assertEqual(result["purchase_plan"]["summary"], "")


if __name__ == "__main__":
    unittest.main()
