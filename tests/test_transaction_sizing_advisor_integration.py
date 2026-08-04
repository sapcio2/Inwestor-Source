from types import SimpleNamespace
import unittest

from app.intelligence.portfolio_ai_advisor import PortfolioAIAdvisor


class TransactionSizingAdvisorIntegrationTests(unittest.TestCase):
    def test_advisor_builds_transaction_sizing_for_best_opportunity(self):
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
        context = SimpleNamespace(
            buying_environment="FAVORABLE",
            market_phase="BULLISH",
            confidence=90,
            summary="Rynek sprzyja zakupom.",
            benchmark="WIG20_PROXY",
            breadth=None,
            regime=SimpleNamespace(
                regime="HEALTHY_BULL",
                confidence=95,
                summary="Zdrowy rynek byka.",
                recommended_exposure_pct=80,
                position_size_pct=90,
                cash_target_min_pct=15,
                cash_target_max_pct=25,
                buy_policy="Kupuj selektywnie.",
                risk_multiplier=0.9,
            ),
        )

        result = advisor.build(
            portfolio_health=health,
            decision_items=(decision,),
            market_context=context,
            positions=(),
        )

        self.assertIsNotNone(result.transaction_sizing)
        self.assertEqual(result.transaction_sizing.ticker, "OPM")
        self.assertGreater(result.transaction_sizing.suggested_quantity, 0)
        self.assertIn(
            result.transaction_sizing.status,
            {"READY", "REDUCED"},
        )

    def test_summary_cash_is_used_when_health_cash_is_missing(self):
        advisor = PortfolioAIAdvisor()
        health = SimpleNamespace(
            cash_pct=16.35,
            portfolio_value=146284.46,
            alerts=(),
            recommendations=(),
            risk_score=20,
            risk_level="LOW",
            overall_score=96,
        )
        summary = SimpleNamespace(
            available_cash=23919.61,
            portfolio_value=122364.85,
        )
        decision = SimpleNamespace(
            ticker="OPM",
            recommendation="BUY",
            score=84,
            confidence=100,
            risk="LOW",
            buy_strength=90,
            margin_of_safety_pct=18.0,
            current_price=50.0,
            explanation="Test",
        )
        context = SimpleNamespace(
            buying_environment="SELECTIVE",
            market_phase="NEUTRAL",
            confidence=80,
            summary="Rynek boczny.",
            benchmark="WIG20_PROXY",
            breadth=None,
            regime=SimpleNamespace(
                regime="SIDEWAYS",
                confidence=95,
                summary="Rynek boczny.",
                recommended_exposure_pct=55,
                position_size_pct=60,
                cash_target_min_pct=25,
                cash_target_max_pct=35,
                buy_policy="Kupuj etapami.",
                risk_multiplier=0.65,
            ),
        )

        result = advisor.build(
            portfolio_health=health,
            portfolio_summary=summary,
            decision_items=(decision,),
            market_context=context,
            positions=(),
        )

        self.assertEqual(result.transaction_sizing.available_cash, 23919.61)
        self.assertAlmostEqual(
            result.transaction_sizing.cash_pct_after_purchase,
            16.35,
            places=2,
        )

    def test_blocked_opportunity_has_blocked_sizing(self):
        advisor = PortfolioAIAdvisor()
        health = SimpleNamespace(
            cash_pct=1.0,
            cash=1000.0,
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

        self.assertEqual(result.transaction_sizing.status, "BLOCKED")
        self.assertEqual(result.transaction_sizing.suggested_quantity, 0)


if __name__ == "__main__":
    unittest.main()
