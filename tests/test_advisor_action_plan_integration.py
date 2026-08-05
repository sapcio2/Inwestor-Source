from types import SimpleNamespace
import unittest

from app.intelligence.portfolio_ai_advisor import PortfolioAIAdvisor


class AdvisorActionPlanIntegrationTests(unittest.TestCase):
    def test_advisor_attaches_action_plan_to_transaction_sizing(self):
        advisor = PortfolioAIAdvisor()
        health = SimpleNamespace(
            cash_pct=20.0,
            cash=20000.0,
            portfolio_value=100000.0,
            alerts=(),
            recommendations=(),
            risk_score=20,
            risk_level="LOW",
            overall_score=90,
        )
        decision = SimpleNamespace(
            ticker="OPM",
            recommendation="BUY",
            score=90,
            confidence=90,
            risk="LOW",
            buy_strength=90,
            margin_of_safety_pct=20.0,
            current_price=50.0,
            explanation="Test",
        )

        result = advisor.build(
            portfolio_health=health,
            decision_items=(decision,),
            positions=(),
        )

        self.assertIsNotNone(result.transaction_sizing)
        self.assertIsNotNone(result.action_plan_steps)
        self.assertGreaterEqual(len(result.action_plan_steps.steps), 2)


if __name__ == "__main__":
    unittest.main()
