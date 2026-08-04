from types import SimpleNamespace
import unittest

from app.intelligence.advisor_narrative import (
    build_advisor_narrative,
)


def strategy(code="STRATEGY_FROM_OPPORTUNITY"):
    return SimpleNamespace(
        title="Rozważ realizację planu dla OPM",
        summary="OPM ma najwyższy potencjał.",
        action="Zrealizuj plan.",
        reason="Score 84.",
        source_code=code,
    )


def context(state):
    return SimpleNamespace(
        buying_environment="FAVORABLE",
        summary="Otoczenie rynku sprzyja zakupom.",
        breadth=SimpleNamespace(state=state),
    )


class AdvisorBreadthNarrativeTests(unittest.TestCase):
    def test_broad_strength_is_mentioned(self):
        result = build_advisor_narrative(
            strategy=strategy(),
            opportunity=None,
            risk=None,
            portfolio_health=None,
            market_context=context("BROAD_STRENGTH"),
        )

        self.assertIn("Szerokość rynku potwierdza", result.summary)

    def test_broad_weakness_is_mentioned(self):
        result = build_advisor_narrative(
            strategy=strategy(),
            opportunity=None,
            risk=None,
            portfolio_health=None,
            market_context=context("BROAD_WEAKNESS"),
        )

        self.assertIn("Większość rynku pozostaje słaba", result.summary)

    def test_breadth_strategy_does_not_duplicate_phrase(self):
        result = build_advisor_narrative(
            strategy=strategy("STRATEGY_MARKET_BREADTH_NEGATIVE"),
            opportunity=None,
            risk=None,
            portfolio_health=None,
            market_context=context("BROAD_WEAKNESS"),
        )

        self.assertNotIn(
            "atrakcyjne wyceny nie uzasadniają",
            result.summary,
        )


if __name__ == "__main__":
    unittest.main()
