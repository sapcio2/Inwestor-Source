from types import SimpleNamespace
import unittest

from app.intelligence.portfolio_ai_advisor import (
    PortfolioAIAdvisor,
)


def health():
    return SimpleNamespace(
        cash_pct=15.0,
        alerts=(),
        recommendations=(),
        risk_score=20,
        risk_level="LOW",
    )


def decision():
    return SimpleNamespace(
        ticker="OPM",
        recommendation="BUY",
        score=88,
        confidence=90,
        risk="LOW",
        buy_strength=90,
        margin_of_safety_pct=18.0,
        priority=1,
        explanation="Test",
    )


def context(environment, phase):
    return SimpleNamespace(
        buying_environment=environment,
        market_phase=phase,
        confidence=90,
        summary=f"Rynek: {environment}.",
        benchmark="WIG20_PROXY",
    )


class MarketContextIntelligenceTests(unittest.TestCase):
    def setUp(self):
        self.advisor = PortfolioAIAdvisor()

    def test_avoid_environment_blocks_purchase(self):
        result = self.advisor.build(
            portfolio_health=health(),
            decision_items=(decision(),),
            market_context=context("AVOID", "STRESSED"),
        )

        self.assertEqual(
            result.opportunity.source_code,
            "BLOCKED_OPPORTUNITY",
        )
        self.assertEqual(
            result.primary.source_code,
            "STRATEGY_MARKET_AVOID",
        )

    def test_favorable_environment_keeps_purchase_actionable(self):
        result = self.advisor.build(
            portfolio_health=health(),
            decision_items=(decision(),),
            market_context=context("FAVORABLE", "BULLISH"),
        )

        self.assertEqual(
            result.opportunity.source_code,
            "BEST_OPPORTUNITY",
        )
        self.assertIn(
            "wspiera realizację",
            result.opportunity.action,
        )


if __name__ == "__main__":
    unittest.main()
