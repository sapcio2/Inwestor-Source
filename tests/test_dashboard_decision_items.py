from types import SimpleNamespace
import unittest

from app.intelligence.dashboard_intelligence import (
    DashboardIntelligence,
)


class FakePortfolioService:
    def get_summary(self):
        return SimpleNamespace(available_cash=1000.0)

    def get_positions(self):
        return [
            SimpleNamespace(
                ticker="PZU",
                name="PZU SA",
                market="GPW",
                currency="PLN",
                sector="Ubezpieczenia",
                current_price=67.35,
                value_pln=10000.0,
            )
        ]


class FakePortfolioIntelligence:
    def rank_portfolio(self, positions):
        return SimpleNamespace(
            insights=[
                SimpleNamespace(
                    ticker="PZU",
                    buy_strength=85,
                    sell_strength=15,
                )
            ],
            portfolio_score=70,
        )


class FakePurchaseService:
    def get_purchase_plan(self, **kwargs):
        return {"recommendations": []}


class FakeDecisionEngine:
    def build(self, **kwargs):
        return SimpleNamespace(
            focus_ticker="",
        )


class FakeDecisionService:
    def get_decisions(self, **kwargs):
        return [
            SimpleNamespace(
                ticker="PZU",
                score=81,
            )
        ]


class FakePortfolioHealthEngine:
    def __init__(self):
        self.calls = []

    def evaluate(self, **kwargs):
        self.calls.append(kwargs)
        return SimpleNamespace(
            overall_score=72,
            risk_score=38,
            risk_level="MEDIUM",
            diversification_score=65,
            cash_score=80,
            alerts=(),
            recommendations=(),
        )


class FakePortfolioAIAdvisor:
    def __init__(self):
        self.calls = []

    def build(self, **kwargs):
        self.calls.append(kwargs)
        return SimpleNamespace(
            headline="Odbuduj bufor gotówkowy",
            summary="Wstrzymaj nowe zakupy.",
            primary=SimpleNamespace(
                priority=98,
                category="RISK",
            ),
            opportunity=None,
            risk=None,
            recommendations=(),
        )


class FakeDecisionItemBuilder:
    def __init__(self):
        self.calls = []

    def build(self, **kwargs):
        self.calls.append(kwargs)
        return (
            SimpleNamespace(
                ticker="PZU",
                current_price=67.35,
            ),
        )


class EmptyEventsService:
    def get_upcoming_events(self, **kwargs):
        return []


class EmptyPriorityEngine:
    def build_status(self):
        return None


class DashboardDecisionItemsTests(unittest.TestCase):
    def test_dashboard_builds_shared_decision_items(self):
        builder = FakeDecisionItemBuilder()
        health_engine = FakePortfolioHealthEngine()
        advisor = FakePortfolioAIAdvisor()
        dashboard = DashboardIntelligence(
            portfolio_service_instance=FakePortfolioService(),
            portfolio_intelligence_instance=FakePortfolioIntelligence(),
            purchase_service_instance=FakePurchaseService(),
            decision_engine_instance=FakeDecisionEngine(),
            action_recommendation_engine_instance=SimpleNamespace(),
            decision_item_builder_instance=builder,
            portfolio_health_engine_instance=health_engine,
            portfolio_ai_advisor_instance=advisor,
            decision_service_instance=FakeDecisionService(),
            events_service_instance=EmptyEventsService(),
            priority_engine_instance=EmptyPriorityEngine(),
        )

        result = dashboard.build(force_refresh=True)

        self.assertEqual(
            result.decision_items[0].ticker,
            "PZU",
        )
        self.assertEqual(len(builder.calls), 1)
        self.assertEqual(
            builder.calls[0]["decisions"][0].ticker,
            "PZU",
        )
        self.assertEqual(
            builder.calls[0]["positions"][0].current_price,
            67.35,
        )
        self.assertEqual(
            result.portfolio_health.overall_score,
            72,
        )
        self.assertEqual(len(health_engine.calls), 1)
        self.assertEqual(
            health_engine.calls[0]["cash"],
            1000.0,
        )
        self.assertEqual(
            health_engine.calls[0]["positions"][0].ticker,
            "PZU",
        )
        self.assertEqual(
            result.ai_advisor.headline,
            "Odbuduj bufor gotówkowy",
        )
        self.assertEqual(len(advisor.calls), 1)
        self.assertIs(
            advisor.calls[0]["portfolio_health"],
            result.portfolio_health,
        )
        self.assertEqual(
            advisor.calls[0]["decision_items"][0].ticker,
            "PZU",
        )
        self.assertIsNone(advisor.calls[0]["action_plan"])


    def test_portfolio_health_failure_does_not_stop_dashboard(self):
        class FailingHealthEngine:
            def evaluate(self, **kwargs):
                raise RuntimeError("health unavailable")

        dashboard = DashboardIntelligence(
            portfolio_service_instance=FakePortfolioService(),
            portfolio_intelligence_instance=FakePortfolioIntelligence(),
            purchase_service_instance=FakePurchaseService(),
            decision_engine_instance=FakeDecisionEngine(),
            action_recommendation_engine_instance=SimpleNamespace(),
            decision_item_builder_instance=FakeDecisionItemBuilder(),
            portfolio_health_engine_instance=FailingHealthEngine(),
            portfolio_ai_advisor_instance=FakePortfolioAIAdvisor(),
            decision_service_instance=FakeDecisionService(),
            events_service_instance=EmptyEventsService(),
            priority_engine_instance=EmptyPriorityEngine(),
        )

        result = dashboard.build(force_refresh=True)

        self.assertIsNone(result.portfolio_health)
        self.assertTrue(
            any(
                error.startswith("portfolio_health:")
                for error in result.errors
            )
        )
        self.assertEqual(
            result.decision_items[0].ticker,
            "PZU",
        )


    def test_ai_advisor_failure_does_not_stop_dashboard(self):
        class FailingAdvisor:
            def build(self, **kwargs):
                raise RuntimeError("advisor unavailable")

        dashboard = DashboardIntelligence(
            portfolio_service_instance=FakePortfolioService(),
            portfolio_intelligence_instance=FakePortfolioIntelligence(),
            purchase_service_instance=FakePurchaseService(),
            decision_engine_instance=FakeDecisionEngine(),
            action_recommendation_engine_instance=SimpleNamespace(),
            decision_item_builder_instance=FakeDecisionItemBuilder(),
            portfolio_health_engine_instance=FakePortfolioHealthEngine(),
            portfolio_ai_advisor_instance=FailingAdvisor(),
            decision_service_instance=FakeDecisionService(),
            events_service_instance=EmptyEventsService(),
            priority_engine_instance=EmptyPriorityEngine(),
        )

        result = dashboard.build(force_refresh=True)

        self.assertIsNone(result.ai_advisor)
        self.assertTrue(
            any(
                error.startswith("portfolio_ai_advisor:")
                for error in result.errors
            )
        )
        self.assertEqual(result.decision_items[0].ticker, "PZU")


if __name__ == "__main__":
    unittest.main()
