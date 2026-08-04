import unittest
from types import SimpleNamespace

from app.intelligence.market_regime_engine import (
    MarketRegimeEngine,
)


def breadth(state):
    return SimpleNamespace(state=state)


class MarketRegimeEngineTests(unittest.TestCase):
    def setUp(self):
        self.engine = MarketRegimeEngine()

    def test_strong_bull(self):
        result = self.engine.build(
            market_phase="BULLISH",
            trend="UP",
            volatility="LOW",
            buying_environment="FAVORABLE",
            breadth=breadth("BROAD_STRENGTH"),
        )

        self.assertEqual(result.regime, "STRONG_BULL")
        self.assertEqual(result.position_size_pct, 100)
        self.assertEqual(result.recommended_exposure_pct, 90)

    def test_healthy_bull(self):
        result = self.engine.build(
            market_phase="BULLISH",
            trend="UP",
            volatility="MEDIUM",
            buying_environment="FAVORABLE",
            breadth=breadth("MIXED"),
        )

        self.assertEqual(result.regime, "HEALTHY_BULL")

    def test_narrow_bull(self):
        result = self.engine.build(
            market_phase="BULLISH",
            trend="UP",
            volatility="MEDIUM",
            buying_environment="FAVORABLE",
            breadth=breadth("NARROW_STRENGTH"),
        )

        self.assertEqual(result.regime, "NARROW_BULL")

    def test_sideways(self):
        result = self.engine.build(
            market_phase="NEUTRAL",
            trend="SIDEWAYS",
            volatility="MEDIUM",
            buying_environment="SELECTIVE",
            breadth=breadth("MIXED"),
        )

        self.assertEqual(result.regime, "SIDEWAYS")

    def test_distribution(self):
        result = self.engine.build(
            market_phase="NEUTRAL",
            trend="SIDEWAYS",
            volatility="MEDIUM",
            buying_environment="SELECTIVE",
            breadth=breadth("BROAD_WEAKNESS"),
        )

        self.assertEqual(result.regime, "DISTRIBUTION")

    def test_correction(self):
        result = self.engine.build(
            market_phase="BEARISH",
            trend="DOWN",
            volatility="MEDIUM",
            buying_environment="DEFENSIVE",
            breadth=breadth("BROAD_WEAKNESS"),
        )

        self.assertEqual(result.regime, "CORRECTION")
        self.assertEqual(result.position_size_pct, 35)

    def test_panic(self):
        result = self.engine.build(
            market_phase="STRESSED",
            trend="DOWN",
            volatility="HIGH",
            buying_environment="AVOID",
            breadth=breadth("BROAD_WEAKNESS"),
        )

        self.assertEqual(result.regime, "PANIC")
        self.assertEqual(result.position_size_pct, 20)
        self.assertGreaterEqual(result.cash_target_min_pct, 60)

    def test_unknown(self):
        result = self.engine.build()

        self.assertEqual(result.regime, "UNKNOWN")
        self.assertEqual(result.confidence, 40)


if __name__ == "__main__":
    unittest.main()
