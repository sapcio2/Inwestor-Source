from types import SimpleNamespace
import unittest

from app.intelligence.portfolio_ai_advisor import PortfolioAIAdvisor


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


def market_without_regime(*, breadth_state, environment="FAVORABLE"):
    return SimpleNamespace(
        buying_environment=environment,
        market_phase="BULLISH",
        confidence=90,
        summary="Rynek sprzyja zakupom.",
        benchmark="WIG20_PROXY",
        breadth=SimpleNamespace(
            state=breadth_state,
            confidence=90,
            summary=f"Szerokość rynku: {breadth_state}.",
        ),
    )


class MarketRegimeCompatibilityTests(unittest.TestCase):
    def setUp(self):
        self.advisor = PortfolioAIAdvisor()

    def build(self, context):
        return self.advisor.build(
            portfolio_health=health(),
            decision_items=(decision(),),
            market_context=context,
        )

    def test_missing_regime_preserves_broad_strength_adjustment(self):
        result = self.build(
            market_without_regime(
                breadth_state="BROAD_STRENGTH",
            )
        )

        self.assertIn(
            "Szerokość rynku potwierdza",
            result.opportunity.action,
        )

    def test_missing_regime_preserves_narrow_strength_warning(self):
        result = self.build(
            market_without_regime(
                breadth_state="NARROW_STRENGTH",
            )
        )

        self.assertIn(
            "Trend jest jednak wąski",
            result.opportunity.action,
        )

    def test_missing_regime_preserves_broad_weakness_warning(self):
        result = self.build(
            market_without_regime(
                breadth_state="BROAD_WEAKNESS",
            )
        )

        self.assertIn(
            "Większość rynku pozostaje słaba",
            result.opportunity.action,
        )

    def test_missing_regime_preserves_defensive_market_action(self):
        context = market_without_regime(
            breadth_state="UNKNOWN",
            environment="DEFENSIVE",
        )
        context.market_phase = "BEARISH"
        context.summary = "Rynek jest słaby."

        result = self.build(context)

        self.assertIn(
            "mniejszą transzę",
            result.opportunity.action,
        )


if __name__ == "__main__":
    unittest.main()
