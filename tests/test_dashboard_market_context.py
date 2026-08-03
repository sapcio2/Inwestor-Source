from types import SimpleNamespace
import unittest

from app.intelligence.dashboard_intelligence import (
    DashboardIntelligence,
)


class PortfolioServiceStub:
    def get_summary(self):
        return SimpleNamespace(available_cash=10000.0)

    def get_positions(self):
        return []


class PortfolioIntelligenceStub:
    def rank_portfolio(self, positions):
        return SimpleNamespace(insights=[], portfolio_score=0)


class PurchaseServiceStub:
    def get_purchase_plan(self, **kwargs):
        return {}


class DecisionEngineStub:
    def build(self, **kwargs):
        return SimpleNamespace(focus_ticker="")


class DecisionItemBuilderStub:
    def build(self, **kwargs):
        return ()


class DecisionServiceStub:
    def get_decisions(self, **kwargs):
        return []


class EventsServiceStub:
    def get_upcoming_events(self, **kwargs):
        return []


class PriorityEngineStub:
    def build_status(self):
        return None


class FoundationAdapter:
    def load(self):
        return {
            "benchmark": "WIG20",
            "change_1d_pct": None,
            "change_20d_pct": None,
            "volatility_pct": None,
            "source": "FOUNDATION",
        }


class DashboardMarketContextTests(unittest.TestCase):
    def build_dashboard(
        self,
        market_engine=None,
        market_adapter=None,
    ):
        return DashboardIntelligence(
            portfolio_service_instance=PortfolioServiceStub(),
            portfolio_intelligence_instance=PortfolioIntelligenceStub(),
            purchase_service_instance=PurchaseServiceStub(),
            decision_engine_instance=DecisionEngineStub(),
            action_recommendation_engine_instance=SimpleNamespace(),
            decision_item_builder_instance=DecisionItemBuilderStub(),
            market_context_engine_instance=market_engine,
            market_context_adapter_instance=(
                market_adapter or FoundationAdapter()
            ),
            decision_service_instance=DecisionServiceStub(),
            events_service_instance=EventsServiceStub(),
            priority_engine_instance=PriorityEngineStub(),
        )

    def test_foundation_market_context_is_added(self):
        result = self.build_dashboard().build(force_refresh=True)

        self.assertIsNotNone(result.market_context)
        self.assertEqual(
            result.market_context.market_phase,
            "NEUTRAL",
        )
        self.assertEqual(
            result.market_context.buying_environment,
            "SELECTIVE",
        )
        self.assertEqual(result.errors, ())

    def test_market_context_failure_does_not_stop_dashboard(self):
        class FailingEngine:
            def build(self):
                raise RuntimeError("market context unavailable")

        result = self.build_dashboard(
            market_engine=FailingEngine()
        ).build(force_refresh=True)

        self.assertIsNone(result.market_context)
        self.assertTrue(
            any(
                error.startswith("market_context:")
                for error in result.errors
            )
        )


if __name__ == "__main__":
    unittest.main()
