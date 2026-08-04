from types import SimpleNamespace
import unittest

from app.intelligence.advisor_narrative import build_advisor_narrative


def strategy(code="STRATEGY_FROM_OPPORTUNITY"):
    return SimpleNamespace(
        title="Rozważ realizację planu dla OPM",
        summary="OPM ma najwyższy potencjał.",
        action="Zrealizuj plan.",
        reason="Score 84.",
        source_code=code,
    )


def context(regime_name, position_size, exposure, cash_min, cash_max):
    return SimpleNamespace(
        buying_environment="FAVORABLE",
        summary="Rynek sprzyja zakupom.",
        breadth=None,
        regime=SimpleNamespace(
            regime=regime_name,
            position_size_pct=position_size,
            recommended_exposure_pct=exposure,
            cash_target_min_pct=cash_min,
            cash_target_max_pct=cash_max,
        ),
    )


class AdvisorRegimeNarrativeTests(unittest.TestCase):
    def test_strong_bull_mentions_full_transaction(self):
        result = build_advisor_narrative(
            strategy=strategy(),
            opportunity=None,
            risk=None,
            portfolio_health=None,
            market_context=context("STRONG_BULL", 100, 90, 10, 20),
        )

        self.assertIn("100% standardowej transzy", result.summary)
        self.assertIn("ekspozycji 90%", result.summary)

    def test_correction_mentions_cash_policy(self):
        result = build_advisor_narrative(
            strategy=strategy(),
            opportunity=None,
            risk=None,
            portfolio_health=None,
            market_context=context("CORRECTION", 35, 30, 45, 60),
        )

        self.assertIn("35%", result.summary)
        self.assertIn("45–60%", result.summary)

    def test_panic_mentions_purchase_block(self):
        result = build_advisor_narrative(
            strategy=strategy(),
            opportunity=None,
            risk=None,
            portfolio_health=None,
            market_context=context("PANIC", 20, 20, 60, 80),
        )

        self.assertIn("wstrzymuje standardowe zakupy", result.summary)

    def test_regime_strategy_does_not_duplicate_regime_phrase(self):
        result = build_advisor_narrative(
            strategy=strategy("STRATEGY_MARKET_REGIME_CORRECTION"),
            opportunity=None,
            risk=None,
            portfolio_health=None,
            market_context=context("CORRECTION", 35, 30, 45, 60),
        )

        self.assertNotIn("ogranicza nową transzę", result.summary)


if __name__ == "__main__":
    unittest.main()
