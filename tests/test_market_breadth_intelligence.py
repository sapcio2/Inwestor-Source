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
        overall_score=90,
    )


def decision():
    return SimpleNamespace(
        ticker="OPM",
        recommendation="BUY",
        score=84,
        confidence=100,
        risk="LOW",
        buy_strength=90,
        margin_of_safety_pct=18.0,
        priority=1,
        explanation="Test",
    )


def market_context(state):
    return SimpleNamespace(
        buying_environment="FAVORABLE",
        market_phase="BULLISH",
        confidence=90,
        summary="Rynek sprzyja zakupom.",
        benchmark="WIG20_PROXY",
        breadth=SimpleNamespace(
            state=state,
            confidence=90,
            summary=f"Szerokość rynku: {state}.",
            advancing_pct=70.0,
            above_ma_pct=68.0,
        ),
    )


class MarketBreadthIntelligenceTests(unittest.TestCase):
    def setUp(self):
        self.advisor = PortfolioAIAdvisor()

    def build(self, state):
        return self.advisor.build(
            portfolio_health=health(),
            decision_items=(decision(),),
            market_context=market_context(state),
        )

    def test_broad_strength_increases_priority(self):
        unknown = self.build("UNKNOWN")
        strong = self.build("BROAD_STRENGTH")

        self.assertEqual(
            strong.opportunity.priority,
            min(99, unknown.opportunity.priority + 10),
        )
        self.assertGreater(
            strong.opportunity.expected_impact,
            unknown.opportunity.expected_impact,
        )
        self.assertIn(
            "Szerokość rynku potwierdza",
            strong.opportunity.action,
        )

    def test_narrow_strength_adds_caution(self):
        unknown = self.build("UNKNOWN")
        narrow = self.build("NARROW_STRENGTH")

        self.assertEqual(
            narrow.opportunity.priority,
            min(99, unknown.opportunity.priority + 4),
        )
        self.assertIn("Trend jest jednak wąski", narrow.opportunity.action)

    def test_broad_weakness_reduces_priority(self):
        unknown = self.build("UNKNOWN")
        weak = self.build("BROAD_WEAKNESS")

        self.assertEqual(
            weak.opportunity.priority,
            max(0, unknown.opportunity.priority - 15),
        )
        self.assertLess(
            weak.opportunity.expected_impact,
            unknown.opportunity.expected_impact,
        )
        self.assertIn("Większość rynku pozostaje słaba", weak.opportunity.action)

    def test_positive_breadth_recommendation_is_added(self):
        result = self.build("BROAD_STRENGTH")

        item = next(
            recommendation
            for recommendation in result.recommendations
            if recommendation.source_code == "MARKET_BREADTH_POSITIVE"
        )
        self.assertEqual(item.category, "MARKET")
        self.assertEqual(item.confidence, 90)

    def test_negative_breadth_becomes_strategy(self):
        result = self.build("BROAD_WEAKNESS")

        self.assertEqual(
            result.primary.source_code,
            "STRATEGY_MARKET_BREADTH_NEGATIVE",
        )
        self.assertIn("Ogranicz nowe zakupy", result.primary.title)


if __name__ == "__main__":
    unittest.main()
