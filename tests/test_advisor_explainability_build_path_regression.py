from types import SimpleNamespace
import unittest

from app.intelligence.portfolio_ai_advisor import PortfolioAIAdvisor


class AdvisorExplainabilityBuildPathRegressionTests(unittest.TestCase):
    def test_standard_build_path_attaches_explainability(self):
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

        self.assertIsNotNone(result.advisor_explainability)
        self.assertTrue(result.advisor_explainability.headline)
        self.assertTrue(result.advisor_explainability.primary_reason)

    def test_explainability_engine_receives_supported_arguments_only(self):
        class SpyExplainabilityEngine:
            def __init__(self):
                self.calls = []

            def build(self, **kwargs):
                self.calls.append(kwargs)
                return SimpleNamespace(
                    headline="Test",
                    primary_reason="Test",
                    positive_reasons=(),
                    caution_reasons=(),
                )

        spy = SpyExplainabilityEngine()
        advisor = PortfolioAIAdvisor(
            explainability_engine=spy,
        )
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

        self.assertEqual(len(spy.calls), 1)
        self.assertNotIn(
            "advisor_explainability",
            spy.calls[0],
        )
        self.assertEqual(
            result.advisor_explainability.headline,
            "Test",
        )


if __name__ == "__main__":
    unittest.main()
