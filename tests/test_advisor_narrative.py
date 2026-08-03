from types import SimpleNamespace
import unittest

from app.intelligence.advisor_narrative import (
    build_advisor_narrative,
)


class AdvisorNarrativeTests(unittest.TestCase):
    def test_critical_cash_creates_natural_executive_summary(self):
        strategy = SimpleNamespace(
            title="Odbuduj bufor gotówkowy przed kolejnymi zakupami",
            summary="Ogranicz nowe zakupy do czasu zwiększenia gotówki.",
            action="Ogranicz nowe zakupy.",
            reason="Gotówka jest zbyt niska.",
            source_code="STRATEGY_BUILD_CASH_BUFFER",
        )
        opportunity = SimpleNamespace(
            affected_ticker="OPM",
            blocking_issue="Krytycznie niski poziom gotówki.",
        )
        risk = SimpleNamespace(
            source_code="LOW_CASH",
            summary="Wolna gotówka stanowi mniej niż 5% portfela.",
        )
        health = SimpleNamespace(
            overall_score=69,
            risk_level="LOW",
            cash_pct=0.66,
        )

        result = build_advisor_narrative(
            strategy=strategy,
            opportunity=opportunity,
            risk=risk,
            portfolio_health=health,
        )

        self.assertEqual(result.headline, strategy.title)
        self.assertIn("0.66%", result.summary)
        self.assertIn("OPM", result.summary)
        self.assertIn("odłożyć", result.summary)
        self.assertNotIn("Największym ryzykiem", result.summary)

    def test_ready_opportunity_is_described_as_actionable(self):
        strategy = SimpleNamespace(
            title="Rozważ realizację planu dla KGH",
            summary="KGH ma najwyższy łączny potencjał.",
            action="Zrealizuj plan wejścia.",
            reason="Score 92/100.",
            source_code="STRATEGY_FROM_OPPORTUNITY",
        )
        opportunity = SimpleNamespace(
            affected_ticker="KGH",
            blocking_issue="",
        )
        health = SimpleNamespace(
            overall_score=82,
            risk_level="LOW",
            cash_pct=12.0,
        )

        result = build_advisor_narrative(
            strategy=strategy,
            opportunity=opportunity,
            risk=None,
            portfolio_health=health,
        )

        self.assertIn("dobra", result.summary)
        self.assertIn("KGH", result.summary)
        self.assertIn("planem wejścia", result.summary)

    def test_missing_strategy_returns_stable_message(self):
        result = build_advisor_narrative(
            strategy=None,
            opportunity=None,
            risk=None,
            portfolio_health=None,
        )

        self.assertEqual(result.headline, "Brak pilnych działań")
        self.assertIn("natychmiastowej reakcji", result.summary)


    def test_strategy_suppresses_equivalent_risk_diagnosis(self):
        strategy = SimpleNamespace(
            title="Odbuduj bufor gotówkowy przed kolejnymi zakupami",
            summary="Ogranicz nowe zakupy.",
            action="Ogranicz nowe zakupy.",
            reason="Gotówka jest zbyt niska.",
            source_code="STRATEGY_BUILD_CASH_BUFFER",
        )
        risk = SimpleNamespace(
            source_code="LOW_CASH",
            summary="Wolna gotówka stanowi mniej niż 5% portfela.",
        )
        health = SimpleNamespace(
            overall_score=69,
            risk_level="LOW",
            cash_pct=0.66,
        )

        result = build_advisor_narrative(
            strategy=strategy,
            opportunity=None,
            risk=risk,
            portfolio_health=health,
        )

        self.assertNotIn("Największym ryzykiem", result.summary)
        self.assertEqual(result.summary.count("gotówk"), 1)


if __name__ == "__main__":
    unittest.main()
