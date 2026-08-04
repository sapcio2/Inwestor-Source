import unittest

from app.intelligence.market_context_engine import (
    MarketContextEngine,
)


class MarketContextEngineTests(unittest.TestCase):
    def setUp(self):
        self.engine = MarketContextEngine()

    def test_missing_data_returns_neutral_foundation(self):
        result = self.engine.build()

        self.assertEqual(result.market_phase, "NEUTRAL")
        self.assertEqual(result.trend, "SIDEWAYS")
        self.assertEqual(result.volatility, "UNKNOWN")
        self.assertEqual(result.buying_environment, "SELECTIVE")
        self.assertEqual(result.confidence, 50)

    def test_bullish_low_volatility_is_favorable(self):
        result = self.engine.build(
            benchmark="WIG20",
            change_1d_pct=0.8,
            change_20d_pct=6.2,
            volatility_pct=13.0,
            source="TEST",
        )

        self.assertEqual(result.market_phase, "BULLISH")
        self.assertEqual(result.trend, "UP")
        self.assertEqual(result.volatility, "LOW")
        self.assertEqual(result.buying_environment, "FAVORABLE")
        self.assertEqual(result.confidence, 90)
        self.assertEqual(result.benchmark, "WIG20")

    def test_bearish_market_is_defensive(self):
        result = self.engine.build(
            change_20d_pct=-7.0,
            volatility_pct=20.0,
        )

        self.assertEqual(result.market_phase, "BEARISH")
        self.assertEqual(result.buying_environment, "DEFENSIVE")

    def test_high_volatility_selloff_is_stressed(self):
        result = self.engine.build(
            change_1d_pct=-3.2,
            change_20d_pct=-8.0,
            volatility_pct=34.0,
        )

        self.assertEqual(result.market_phase, "STRESSED")
        self.assertEqual(result.volatility, "HIGH")
        self.assertEqual(result.buying_environment, "AVOID")

    def test_sideways_market_is_selective(self):
        result = self.engine.build(
            change_1d_pct=0.2,
            change_20d_pct=1.2,
            volatility_pct=18.0,
        )

        self.assertEqual(result.market_phase, "NEUTRAL")
        self.assertEqual(result.trend, "SIDEWAYS")
        self.assertEqual(result.buying_environment, "SELECTIVE")

    def test_breadth_is_attached_to_market_context(self):
        result = self.engine.build(
            change_20d_pct=5.0,
            volatility_pct=14.0,
            advances=70,
            declines=20,
            unchanged=10,
            above_ma_pct=68.0,
            breadth_source="TEST",
        )

        self.assertIsNotNone(result.breadth)
        self.assertEqual(
            result.breadth.state,
            "BROAD_STRENGTH",
        )
        self.assertEqual(result.breadth.source, "TEST")

    def test_market_regime_is_attached(self):
        result = self.engine.build(
            change_1d_pct=0.8,
            change_20d_pct=6.2,
            volatility_pct=13.0,
            advances=70,
            declines=20,
            unchanged=10,
            above_ma_pct=68.0,
        )

        self.assertIsNotNone(result.regime)
        self.assertEqual(result.regime.regime, "STRONG_BULL")
        self.assertEqual(result.regime.position_size_pct, 100)

    def test_invalid_numbers_are_treated_as_missing(self):
        result = self.engine.build(
            change_1d_pct="bad",
            change_20d_pct="",
            volatility_pct=None,
        )

        self.assertEqual(result.confidence, 50)
        self.assertIsNone(result.change_1d_pct)


if __name__ == "__main__":
    unittest.main()
