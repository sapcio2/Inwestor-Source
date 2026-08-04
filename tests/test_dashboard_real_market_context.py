from types import SimpleNamespace
import unittest

from app.intelligence.dashboard_intelligence import (
    DashboardIntelligence,
)


class EmptyPortfolioService:
    def get_summary(self):
        return SimpleNamespace(available_cash=0.0)

    def get_positions(self):
        return []


class EmptyPortfolioIntelligence:
    def rank_portfolio(self, positions):
        return SimpleNamespace(insights=[], portfolio_score=0)


class EmptyPurchaseService:
    def get_purchase_plan(self, **kwargs):
        return {}


class EmptyDecisionEngine:
    def build(self, **kwargs):
        return SimpleNamespace(focus_ticker="")


class EmptyDecisionBuilder:
    def build(self, **kwargs):
        return ()


class EmptyDecisionService:
    def get_decisions(self, **kwargs):
        return []


class EmptyEvents:
    def get_upcoming_events(self, **kwargs):
        return []


class EmptyPriority:
    def build_status(self):
        return None


class FakeAdapter:
    def load(self):
        return {
            "benchmark": "WIG20",
            "change_1d_pct": 0.7,
            "change_20d_pct": 5.2,
            "volatility_pct": 14.0,
            "source": "YAHOO_FINANCE",
            "advances": 28,
            "declines": 8,
            "unchanged": 4,
            "above_ma_pct": 72.5,
            "breadth_source": "TEST_BREADTH",
        }


class DashboardRealMarketContextTests(unittest.TestCase):
    def test_dashboard_uses_real_market_adapter_data(self):
        dashboard = DashboardIntelligence(
            portfolio_service_instance=EmptyPortfolioService(),
            portfolio_intelligence_instance=EmptyPortfolioIntelligence(),
            purchase_service_instance=EmptyPurchaseService(),
            decision_engine_instance=EmptyDecisionEngine(),
            action_recommendation_engine_instance=SimpleNamespace(),
            decision_item_builder_instance=EmptyDecisionBuilder(),
            market_context_adapter_instance=FakeAdapter(),
            decision_service_instance=EmptyDecisionService(),
            events_service_instance=EmptyEvents(),
            priority_engine_instance=EmptyPriority(),
        )

        result = dashboard.build(force_refresh=True)

        self.assertEqual(
            result.market_context.benchmark,
            "WIG20",
        )
        self.assertEqual(
            result.market_context.source,
            "YAHOO_FINANCE",
        )
        self.assertEqual(
            result.market_context.market_phase,
            "BULLISH",
        )
        self.assertEqual(
            result.market_context.buying_environment,
            "FAVORABLE",
        )
        self.assertEqual(
            result.market_context.breadth.state,
            "BROAD_STRENGTH",
        )
        self.assertEqual(
            result.market_context.breadth.source,
            "TEST_BREADTH",
        )
        self.assertEqual(result.errors, ())


if __name__ == "__main__":
    unittest.main()
