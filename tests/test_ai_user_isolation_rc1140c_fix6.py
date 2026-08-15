from __future__ import annotations

import unittest

from app.backend.user_dashboard_scope import scope_dashboard_snapshot


class AIUserIsolationRC1140cFix6Tests(unittest.TestCase):
    def test_empty_user_does_not_inherit_private_dashboard_data(self):
        snapshot = {
            "summary": {
                "position_count": 13,
                "portfolio_value_pln": 100000.0,
                "available_cash": 332.52,
                "portfolio_score": 54,
                "largest_position_ticker": "PZU",
                "largest_position_pct": 19.2,
            },
            "positions": [{"ticker": "PZU"}, {"ticker": "OPM"}],
            "ranking": [{"ticker": "PZU"}, {"ticker": "OPM"}],
            "decision_items": [{"ticker": "PZU"}, {"ticker": "OPM"}],
            "decisions": [{"ticker": "PZU"}, {"ticker": "OPM"}],
            "events": [{"ticker": "PZU"}],
            "purchase_plan": {"available_cash": 332.52, "items": [{"ticker": "PZU"}]},
            "recommendation": {
                "title": "Admin recommendation",
                "message": "private",
                "available_cash": 332.52,
            },
            "action_recommendation": {"ticker": "PZU"},
            "portfolio_health": {"largest_position_ticker": "PZU"},
            "ai_advisor": {"top_risk": {"ticker": "PZU"}},
            "market_context": {"regime": {"regime": "NEUTRAL"}},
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

        self.assertEqual(result["positions"], [])
        self.assertEqual(result["ranking"], [])
        self.assertEqual(result["decision_items"], [])
        self.assertEqual(result["decisions"], [])
        self.assertEqual(result["events"], [])
        self.assertIsNone(result["action_recommendation"])
        self.assertIsNone(result["ai_advisor"])
        self.assertEqual(result["purchase_plan"]["items"], [])
        self.assertEqual(result["purchase_plan"]["available_cash"], 0)
        self.assertEqual(result["summary"]["position_count"], 0)
        self.assertEqual(result["summary"]["portfolio_value_pln"], 0.0)
        self.assertEqual(result["summary"]["available_cash"], 0.0)
        self.assertEqual(result["summary"]["portfolio_score"], 0)
        self.assertEqual(result["summary"]["largest_position_ticker"], "")
        self.assertEqual(result["portfolio_health"], health)
        self.assertEqual(result["market_context"], {"regime": {"regime": "NEUTRAL"}})

    def test_owned_user_filters_foreign_tickers(self):
        snapshot = {
            "ranking": [{"ticker": "AAA"}, {"ticker": "ADMIN"}],
            "decision_items": [{"ticker": "AAA"}, {"ticker": "ADMIN"}],
            "decisions": [{"ticker": "AAA"}, {"ticker": "ADMIN"}],
            "events": [{"ticker": "AAA"}, {"ticker": "ADMIN"}],
            "action_recommendation": {"ticker": "ADMIN"},
            "purchase_plan": {"items": [{"ticker": "AAA"}, {"ticker": "ADMIN"}]},
        }
        portfolio = {
            "summary": {"position_count": 1},
            "positions": [{"ticker": "AAA", "value_pln": 1000.0}],
        }

        result = scope_dashboard_snapshot(snapshot, portfolio=portfolio)

        self.assertEqual([x["ticker"] for x in result["ranking"]], ["AAA"])
        self.assertEqual([x["ticker"] for x in result["decisions"]], ["AAA"])
        self.assertEqual([x["ticker"] for x in result["events"]], ["AAA"])
        self.assertEqual([x["ticker"] for x in result["purchase_plan"]["items"]], ["AAA"])
        self.assertIsNone(result["action_recommendation"])


if __name__ == "__main__":
    unittest.main()
