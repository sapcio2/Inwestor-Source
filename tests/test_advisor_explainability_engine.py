from types import SimpleNamespace
import unittest

from app.intelligence.advisor_explainability_engine import (
    AdvisorExplainabilityEngine,
)


class AdvisorExplainabilityEngineTests(unittest.TestCase):
    def setUp(self):
        self.engine = AdvisorExplainabilityEngine()

    def test_human_readable_reasons_are_generated(self):
        result = self.engine.build(
            primary=SimpleNamespace(
                affected_ticker="OPM",
                confidence=100,
                priority=83,
                reason="Score 83/100.",
            ),
            opportunity=None,
            risk=SimpleNamespace(
                title="Koncentracja rynkowa",
                summary="GPW stanowi 80% portfela.",
                priority=82,
            ),
            portfolio_health=SimpleNamespace(
                overall_score=92,
                risk_level="LOW",
            ),
            market_context=SimpleNamespace(
                regime=SimpleNamespace(
                    regime="SIDEWAYS",
                    confidence=85,
                    buy_policy="Kupuj etapami.",
                ),
                breadth=SimpleNamespace(
                    state="UNKNOWN",
                    confidence=40,
                    advancing_pct=0.0,
                    above_ma_pct=0.0,
                ),
            ),
            transaction_sizing=SimpleNamespace(
                status="WATCH",
                blocking_reason="Bufor gotówki blokuje zakup.",
                missing_cash_to_start_purchase=12500.0,
            ),
            advisor_confidence=None,
        )

        titles = [
            item.title
            for item in (
                result.positive_reasons
                + result.caution_reasons
            )
        ]

        self.assertTrue(
            any("Portfel" in title for title in titles)
        )
        self.assertTrue(
            any("szerokości rynku" in title for title in titles)
        )
        self.assertTrue(
            any("Bufor gotówki" in title for title in titles)
        )
        self.assertNotIn("Decision Engine", titles)
        self.assertNotIn("Portfolio Health", titles)

    def test_reasons_are_sorted_by_impact(self):
        result = self.engine.build(
            primary=SimpleNamespace(
                affected_ticker="OPM",
                confidence=70,
                priority=70,
            ),
            opportunity=None,
            risk=None,
            portfolio_health=SimpleNamespace(
                overall_score=95,
                risk_level="LOW",
            ),
            market_context=None,
            transaction_sizing=SimpleNamespace(
                status="WATCH",
                missing_cash_to_start_purchase=10000.0,
                blocking_reason="",
            ),
            advisor_confidence=None,
        )

        impacts = [
            item.impact
            for item in result.caution_reasons
        ]
        self.assertEqual(impacts, sorted(impacts, reverse=True))

    def test_ready_status_has_purchase_headline(self):
        result = self.engine.build(
            primary=None,
            opportunity=None,
            risk=None,
            portfolio_health=None,
            market_context=None,
            transaction_sizing=SimpleNamespace(
                status="READY",
                suggested_amount=1000.0,
                suggested_quantity=10,
            ),
            advisor_confidence=None,
        )

        self.assertEqual(
            result.headline,
            "Dlaczego zakup jest możliwy?",
        )


if __name__ == "__main__":
    unittest.main()
