from __future__ import annotations

import unittest

from app.backend.user_dashboard_scope import scope_dashboard_snapshot


class DashboardScopeFix71RegressionTests(unittest.TestCase):
    def test_nonempty_user_keeps_dashboard_health_and_calendar(self):
        snapshot = {
            "summary": {"position_count": 1},
            "positions": [{"ticker": "PZU"}],
            "portfolio_health": {"score": 77, "risk_score": 38},
            "events": [
                {"ticker": "PZU", "title": "Raport"},
                {"ticker": "ENA", "title": "Raport watchlist"},
            ],
            "ranking": [{"ticker": "PZU"}],
            "decision_items": [{"ticker": "PZU"}],
            "decisions": [{"ticker": "PZU"}],
        }
        portfolio = {
            "summary": {"position_count": 1, "value_pln": 1000.0},
            "positions": [{"ticker": "PZU", "value_pln": 1000.0}],
        }
        financial_health = {
            "portfolio_value_pln": 1000.0,
            "position_count": 1,
            "ranking": [{"ticker": "PZU", "score": 44.4}],
            "top_risk_flags": [],
        }

        result = scope_dashboard_snapshot(
            snapshot,
            portfolio=portfolio,
            financial_health=financial_health,
        )

        self.assertEqual(result["portfolio_health"], snapshot["portfolio_health"])
        # Zwykły niepusty użytkownik zachowuje tylko własne eventy.
        # Pełny legacy kalendarz portfolio + watchlisty przywracany jest
        # wyłącznie administratorowi w InternalAPI.
        self.assertEqual(result["events"], [{"ticker": "PZU", "title": "Raport"}])

    def test_empty_user_stays_isolated(self):
        snapshot = {
            "summary": {"position_count": 3},
            "positions": [{"ticker": "PZU"}],
            "portfolio_health": {"score": 77},
            "events": [{"ticker": "ENA"}],
            "decision_items": [{"ticker": "PZU"}],
            "decisions": [{"ticker": "PZU"}],
            "ai_advisor": {"portfolio_priority": {"ticker": "PZU"}},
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
        financial_health = {
            "portfolio_value_pln": 0.0,
            "position_count": 0,
            "ranking": [],
            "top_risk_flags": [],
        }

        result = scope_dashboard_snapshot(
            snapshot,
            portfolio=portfolio,
            financial_health=financial_health,
        )

        self.assertEqual(result["events"], [])
        self.assertEqual(result["decision_items"], [])
        self.assertEqual(result["decisions"], [])
        self.assertIsNone(result["ai_advisor"])
        self.assertEqual(result["portfolio_health"], financial_health)


if __name__ == "__main__":
    unittest.main()
