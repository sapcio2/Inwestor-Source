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
                current_price=67.35,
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
        dashboard = DashboardIntelligence(
            portfolio_service_instance=FakePortfolioService(),
            portfolio_intelligence_instance=FakePortfolioIntelligence(),
            purchase_service_instance=FakePurchaseService(),
            decision_engine_instance=FakeDecisionEngine(),
            action_recommendation_engine_instance=SimpleNamespace(),
            decision_item_builder_instance=builder,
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


if __name__ == "__main__":
    unittest.main()
