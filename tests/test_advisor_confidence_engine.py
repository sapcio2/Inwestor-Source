from types import SimpleNamespace
import unittest

from app.intelligence.advisor_confidence_engine import (
    AdvisorConfidenceEngine,
)


class AdvisorConfidenceEngineTests(unittest.TestCase):
    def setUp(self):
        self.engine = AdvisorConfidenceEngine()

    def test_strong_signals_create_high_confidence(self):
        result = self.engine.build(
            primary=SimpleNamespace(confidence=95, priority=90),
            opportunity=SimpleNamespace(confidence=95, priority=90),
            portfolio_health=SimpleNamespace(
                overall_score=95,
                risk_level="LOW",
            ),
            market_context=SimpleNamespace(
                regime=SimpleNamespace(
                    regime="STRONG_BULL",
                    confidence=95,
                ),
                breadth=SimpleNamespace(
                    state="BROAD_STRENGTH",
                    confidence=90,
                ),
            ),
            transaction_sizing=SimpleNamespace(status="READY"),
        )

        self.assertGreaterEqual(result.score, 85)
        self.assertEqual(result.level, "VERY_HIGH")
        self.assertGreater(len(result.positive_factors), 0)

    def test_missing_data_lowers_confidence(self):
        result = self.engine.build(
            primary=None,
            opportunity=None,
            portfolio_health=None,
            market_context=None,
            transaction_sizing=None,
        )

        self.assertLess(result.score, 30)
        self.assertEqual(result.level, "VERY_LOW")
        self.assertGreater(len(result.negative_factors), 0)

    def test_blocked_sizing_is_not_zero_confidence(self):
        result = self.engine.build(
            primary=SimpleNamespace(confidence=80, priority=80),
            opportunity=SimpleNamespace(confidence=80, priority=80),
            portfolio_health=SimpleNamespace(
                overall_score=90,
                risk_level="LOW",
            ),
            market_context=None,
            transaction_sizing=SimpleNamespace(status="BLOCKED"),
        )

        self.assertGreater(result.score, 30)
        self.assertTrue(
            any(
                item.code == "TRANSACTION_SIZING"
                for item in result.components
            )
        )

    def test_score_is_always_bounded(self):
        result = self.engine.build(
            primary=SimpleNamespace(confidence=999, priority=999),
            opportunity=None,
            portfolio_health=SimpleNamespace(
                overall_score=999,
                risk_level="LOW",
            ),
            market_context=SimpleNamespace(
                regime=SimpleNamespace(
                    regime="STRONG_BULL",
                    confidence=999,
                ),
                breadth=SimpleNamespace(
                    state="BROAD_STRENGTH",
                    confidence=999,
                ),
            ),
            transaction_sizing=SimpleNamespace(status="READY"),
        )

        self.assertLessEqual(result.score, 100)


if __name__ == "__main__":
    unittest.main()
