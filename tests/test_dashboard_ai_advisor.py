from types import SimpleNamespace
import unittest

from app.intelligence.dashboard_intelligence import (
    DashboardIntelligence,
)
from app.intelligence.portfolio_ai_advisor import (
    PortfolioAIAdvisor,
)


class RecordingAdvisor:
    """Records arguments while delegating to the real advisor engine."""

    def __init__(self):
        self.calls = []
        self.delegate = PortfolioAIAdvisor()

    def build(self, **kwargs):
        self.calls.append(kwargs)
        return self.delegate.build(**kwargs)


class FixedMarketAdapter:
    def load(self):
        return {
            "benchmark": "WIG20_PROXY",
            "change_1d_pct": 0.5,
            "change_20d_pct": 5.5,
            "volatility_pct": 16.0,
            "source": "YAHOO_FINANCE_ETF_PROXY",
        }


class PortfolioServiceStub:
    def get_summary(self):
        # 500 PLN przy 39 000 PLN pozycji daje około 1,27% gotówki,
        # czyli poniżej progu CRITICAL_CASH_PCT = 2%.
        return SimpleNamespace(available_cash=500.0)

    def get_positions(self):
        return [
            SimpleNamespace(
                ticker="PKO",
                value_pln=16000.0,
                sector="Finanse",
                market="GPW",
                currency="PLN",
            ),
            SimpleNamespace(
                ticker="PZU",
                value_pln=12000.0,
                sector="Ubezpieczenia",
                market="GPW",
                currency="PLN",
            ),
            SimpleNamespace(
                ticker="MSFT",
                value_pln=11000.0,
                sector="Technologia",
                market="USA",
                currency="USD",
            ),
        ]


class PortfolioIntelligenceStub:
    def rank_portfolio(self, positions):
        return SimpleNamespace(insights=[], portfolio_score=60)


class PurchaseServiceStub:
    def get_purchase_plan(self, **kwargs):
        return {}


class DecisionEngineStub:
    def build(self, **kwargs):
        return SimpleNamespace(focus_ticker="")


class DecisionItemBuilderStub:
    def build(self, **kwargs):
        return (
            SimpleNamespace(
                ticker="PZU",
                recommendation="BUY",
                score=88,
                confidence=85,
                risk="LOW",
                buy_strength=90,
                margin_of_safety_pct=18.0,
            ),
        )


class DecisionServiceStub:
    def get_decisions(self, **kwargs):
        return []


class EventsServiceStub:
    def get_upcoming_events(self, **kwargs):
        return []


class PriorityEngineStub:
    def build_status(self):
        return None


class DashboardAIAdvisorIntegrationTests(unittest.TestCase):
    def test_real_advisor_uses_dashboard_health_and_decisions(self):
        advisor = RecordingAdvisor()
        dashboard = DashboardIntelligence(
            portfolio_service_instance=PortfolioServiceStub(),
            portfolio_intelligence_instance=PortfolioIntelligenceStub(),
            purchase_service_instance=PurchaseServiceStub(),
            decision_engine_instance=DecisionEngineStub(),
            action_recommendation_engine_instance=SimpleNamespace(),
            decision_item_builder_instance=DecisionItemBuilderStub(),
            portfolio_ai_advisor_instance=advisor,
            market_context_adapter_instance=FixedMarketAdapter(),
            decision_service_instance=DecisionServiceStub(),
            events_service_instance=EventsServiceStub(),
            priority_engine_instance=PriorityEngineStub(),
        )

        result = dashboard.build(force_refresh=True)

        self.assertIsNotNone(result.portfolio_health)
        self.assertIsNotNone(result.ai_advisor)
        self.assertIsNotNone(result.ai_advisor.primary)
        self.assertIsNotNone(result.ai_advisor.opportunity)
        self.assertEqual(
            result.ai_advisor.opportunity.affected_ticker,
            "PZU",
        )
        self.assertEqual(
            result.ai_advisor.opportunity.source_code,
            "BLOCKED_OPPORTUNITY",
        )
        self.assertIn(
            "niski poziom",
            result.ai_advisor.opportunity.blocking_issue.lower(),
        )
        self.assertEqual(result.errors, ())
        self.assertEqual(len(advisor.calls), 1)
        self.assertIs(
            advisor.calls[0]["portfolio_summary"],
            result.summary,
        )
        self.assertEqual(
            advisor.calls[0]["portfolio_summary"].available_cash,
            500.0,
        )
        self.assertIs(
            advisor.calls[0]["market_context"],
            result.market_context,
        )
        self.assertEqual(
            result.market_context.buying_environment,
            "FAVORABLE",
        )
        self.assertTrue(
            any(
                item.source_code == "MARKET_FAVORABLE"
                for item in result.ai_advisor.recommendations
            )
        )


if __name__ == "__main__":
    unittest.main()
