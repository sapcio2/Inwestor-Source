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


def context(regime_name, *, position_size, exposure, cash_min, cash_max):
    return SimpleNamespace(
        buying_environment="FAVORABLE",
        market_phase="BULLISH",
        confidence=90,
        summary="Rynek sprzyja zakupom.",
        benchmark="WIG20_PROXY",
        breadth=SimpleNamespace(
            state="UNKNOWN",
            confidence=40,
            summary="Brak danych breadth.",
        ),
        regime=SimpleNamespace(
            regime=regime_name,
            confidence=95,
            summary=f"Reżim {regime_name}.",
            recommended_exposure_pct=exposure,
            position_size_pct=position_size,
            cash_target_min_pct=cash_min,
            cash_target_max_pct=cash_max,
            buy_policy=f"Polityka {regime_name}.",
            risk_multiplier=1.0,
        ),
    )


class MarketRegimeDecisionIntelligenceTests(unittest.TestCase):
    def setUp(self):
        self.advisor = PortfolioAIAdvisor()

    def build(self, regime_name, position_size, exposure, cash_min, cash_max):
        return self.advisor.build(
            portfolio_health=health(),
            decision_items=(decision(),),
            market_context=context(
                regime_name,
                position_size=position_size,
                exposure=exposure,
                cash_min=cash_min,
                cash_max=cash_max,
            ),
        )

    def test_strong_bull_allows_full_transaction(self):
        result = self.build("STRONG_BULL", 100, 90, 10, 20)

        self.assertIn("100% standardowej transzy", result.opportunity.action)
        self.assertGreaterEqual(result.opportunity.priority, 85)

    def test_healthy_bull_uses_90_percent_transaction(self):
        result = self.build("HEALTHY_BULL", 90, 80, 15, 25)

        self.assertIn("90% standardowej transzy", result.opportunity.action)

    def test_narrow_bull_reduces_priority(self):
        baseline = self.build("HEALTHY_BULL", 90, 80, 15, 25)
        result = self.build("NARROW_BULL", 70, 65, 20, 30)

        self.assertLess(result.opportunity.priority, baseline.opportunity.priority)
        self.assertIn("70% standardowej transzy", result.opportunity.action)

    def test_sideways_requires_staged_purchase(self):
        result = self.build("SIDEWAYS", 60, 55, 25, 35)

        self.assertIn("podziel zakup na etapy", result.opportunity.action)
        self.assertIn("60% standardowej transzy", result.opportunity.action)

    def test_distribution_prioritizes_cash(self):
        result = self.build("DISTRIBUTION", 45, 40, 35, 50)

        self.assertIn("45%", result.opportunity.action)
        self.assertIn("35–50%", result.opportunity.action)
        self.assertEqual(
            result.primary.source_code,
            "STRATEGY_MARKET_REGIME_DISTRIBUTION",
        )

    def test_correction_allows_only_small_transaction(self):
        result = self.build("CORRECTION", 35, 30, 45, 60)

        self.assertIn("35%", result.opportunity.action)
        self.assertLess(result.opportunity.priority, 80)
        self.assertEqual(
            result.primary.source_code,
            "STRATEGY_MARKET_REGIME_CORRECTION",
        )

    def test_panic_blocks_standard_purchase(self):
        result = self.build("PANIC", 20, 20, 60, 80)

        self.assertEqual(
            result.opportunity.source_code,
            "BLOCKED_REGIME_OPPORTUNITY",
        )
        self.assertEqual(result.opportunity.expected_impact, 0)
        self.assertIn("Reżim PANIC", result.opportunity.blocking_issue)
        self.assertEqual(
            result.primary.source_code,
            "STRATEGY_MARKET_REGIME_PANIC",
        )

    def test_unknown_uses_cautious_transaction(self):
        result = self.build("UNKNOWN", 50, 50, 25, 40)

        self.assertIn("50%", result.opportunity.action)
        self.assertIn("Brak pełnej klasyfikacji", result.opportunity.action)

    def test_regime_policy_recommendation_is_added(self):
        result = self.build("SIDEWAYS", 60, 55, 25, 35)

        item = next(
            recommendation
            for recommendation in result.recommendations
            if recommendation.source_code == "MARKET_REGIME_SIDEWAYS"
        )
        self.assertEqual(item.category, "MARKET")
        self.assertIn("60%", item.reason)


if __name__ == "__main__":
    unittest.main()
