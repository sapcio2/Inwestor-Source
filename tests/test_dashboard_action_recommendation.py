from types import SimpleNamespace
import unittest

from app.intelligence.dashboard_intelligence import (
    DashboardIntelligence,
)


class FakePortfolioService:
    def get_summary(self):
        return SimpleNamespace(available_cash=5000.0)

    def get_positions(self):
        return [
            SimpleNamespace(
                ticker="PZU",
                market="GPW",
            )
        ]


class FakePortfolioIntelligence:
    def rank_portfolio(self, positions):
        insight = SimpleNamespace(
            ticker="PZU",
            buy_strength=90,
            confidence=85,
            risk="LOW",
        )
        return SimpleNamespace(
            insights=[insight],
            portfolio_score=70,
        )


class FakePurchaseService:
    def get_purchase_plan(self, **kwargs):
        return {
            "recommendations": [
                SimpleNamespace(
                    ticker="PZU",
                    quantity=20,
                    amount_pln=1300.0,
                    action="USTAW LIMIT",
                    buy_strength=90,
                    risk="LOW",
                    reasons=[],
                    warnings=[],
                )
            ]
        }


class FakeDecisionEngine:
    def build(self, **kwargs):
        return SimpleNamespace(
            focus_ticker="PZU",
            confidence=85,
        )


class FakeActionRecommendationEngine:
    def __init__(self):
        self.calls = []

    def build(self, ticker, **kwargs):
        self.calls.append((ticker, kwargs))
        return SimpleNamespace(
            ticker=ticker,
            action="KUP",
            status="READY",
        )


class EmptyDecisionService:
    def get_decisions(self, **kwargs):
        return []


class EmptyEventsService:
    def get_upcoming_events(self, **kwargs):
        return []


class FakePriorityEngine:
    def build_status(self):
        return None


class DashboardActionRecommendationTests(unittest.TestCase):
    def test_build_adds_action_recommendation_for_focus_ticker(self):
        action_engine = FakeActionRecommendationEngine()
        dashboard = DashboardIntelligence(
            portfolio_service_instance=FakePortfolioService(),
            portfolio_intelligence_instance=FakePortfolioIntelligence(),
            purchase_service_instance=FakePurchaseService(),
            decision_engine_instance=FakeDecisionEngine(),
            action_recommendation_engine_instance=action_engine,
            decision_service_instance=EmptyDecisionService(),
            events_service_instance=EmptyEventsService(),
            priority_engine_instance=FakePriorityEngine(),
        )

        result = dashboard.build(force_refresh=True)

        self.assertEqual(
            result.action_recommendation.ticker,
            "PZU",
        )
        self.assertEqual(action_engine.calls[0][0], "PZU")
        self.assertIs(
            action_engine.calls[0][1]["purchase_plan"],
            result.purchase_plan,
        )

    def test_missing_focus_ticker_skips_action_engine(self):
        action_engine = FakeActionRecommendationEngine()
        dashboard = DashboardIntelligence(
            portfolio_service_instance=FakePortfolioService(),
            portfolio_intelligence_instance=FakePortfolioIntelligence(),
            purchase_service_instance=FakePurchaseService(),
            decision_engine_instance=SimpleNamespace(
                build=lambda **kwargs: SimpleNamespace(
                    focus_ticker="",
                )
            ),
            action_recommendation_engine_instance=action_engine,
            decision_service_instance=EmptyDecisionService(),
            events_service_instance=EmptyEventsService(),
            priority_engine_instance=FakePriorityEngine(),
        )

        result = dashboard.build(force_refresh=True)

        self.assertIsNone(result.action_recommendation)
        self.assertEqual(action_engine.calls, [])


if __name__ == "__main__":
    unittest.main()
