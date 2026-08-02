from types import SimpleNamespace
import unittest

from app.intelligence.dashboard_intelligence import (
    DashboardIntelligence,
)


class PortfolioServiceStub:
    def get_summary(self):
        return SimpleNamespace(
            available_cash=15000.0,
        )

    def get_positions(self):
        return [
            SimpleNamespace(
                ticker="PKO",
                value_pln=35000.0,
                sector="Finanse",
                market="GPW",
                currency="PLN",
            ),
            SimpleNamespace(
                ticker="PZU",
                value_pln=25000.0,
                sector="Finanse",
                market="GPW",
                currency="PLN",
            ),
            SimpleNamespace(
                ticker="MSFT",
                value_pln=25000.0,
                sector="Technologia",
                market="USA",
                currency="USD",
            ),
        ]


class NoopPortfolioIntelligence:
    def rank_portfolio(self, positions):
        return SimpleNamespace(
            insights=[],
            portfolio_score=0,
        )


class NoopPurchaseService:
    def get_purchase_plan(self, **kwargs):
        return {}


class NoopDecisionEngine:
    def build(self, **kwargs):
        return SimpleNamespace(
            focus_ticker="",
        )


class NoopDecisionItemBuilder:
    def build(self, **kwargs):
        return ()


class NoopDecisionService:
    def get_decisions(self, **kwargs):
        return []


class NoopEventsService:
    def get_upcoming_events(self, **kwargs):
        return []


class NoopPriorityEngine:
    def build_status(self):
        return None


class DashboardPortfolioHealthIntegrationTests(unittest.TestCase):
    def test_real_engine_builds_portfolio_health(self):
        dashboard = DashboardIntelligence(
            portfolio_service_instance=PortfolioServiceStub(),
            portfolio_intelligence_instance=NoopPortfolioIntelligence(),
            purchase_service_instance=NoopPurchaseService(),
            decision_engine_instance=NoopDecisionEngine(),
            action_recommendation_engine_instance=SimpleNamespace(),
            decision_item_builder_instance=NoopDecisionItemBuilder(),
            decision_service_instance=NoopDecisionService(),
            events_service_instance=NoopEventsService(),
            priority_engine_instance=NoopPriorityEngine(),
        )

        result = dashboard.build(force_refresh=True)

        self.assertIsNotNone(result.portfolio_health)
        self.assertEqual(
            result.portfolio_health.portfolio_value,
            100000.0,
        )
        self.assertEqual(
            result.portfolio_health.cash_pct,
            15.0,
        )
        self.assertEqual(
            result.portfolio_health.largest_sector,
            "FINANSE",
        )
        self.assertEqual(
            result.portfolio_health.largest_sector_pct,
            60.0,
        )
        self.assertIn(
            result.portfolio_health.risk_level,
            {"LOW", "MEDIUM", "HIGH"},
        )


if __name__ == "__main__":
    unittest.main()
