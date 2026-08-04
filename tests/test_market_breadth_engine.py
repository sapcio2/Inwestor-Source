import unittest

from app.intelligence.market_breadth_engine import (
    MarketBreadthEngine,
)


class MarketBreadthEngineTests(unittest.TestCase):
    def setUp(self):
        self.engine = MarketBreadthEngine()

    def test_missing_data_returns_unknown(self):
        result = self.engine.build()

        self.assertEqual(result.state, "UNKNOWN")
        self.assertEqual(result.confidence, 40)

    def test_broad_strength(self):
        result = self.engine.build(
            advances=70,
            declines=20,
            unchanged=10,
            above_ma_pct=68,
            source="TEST",
        )

        self.assertEqual(result.state, "BROAD_STRENGTH")
        self.assertEqual(result.advancing_pct, 70.0)
        self.assertEqual(result.confidence, 90)

    def test_narrow_strength(self):
        result = self.engine.build(
            advances=60,
            declines=30,
            unchanged=10,
            above_ma_pct=42,
        )

        self.assertEqual(result.state, "NARROW_STRENGTH")

    def test_broad_weakness(self):
        result = self.engine.build(
            advances=25,
            declines=65,
            unchanged=10,
            above_ma_pct=30,
        )

        self.assertEqual(result.state, "BROAD_WEAKNESS")

    def test_mixed_market(self):
        result = self.engine.build(
            advances=50,
            declines=45,
            unchanged=5,
            above_ma_pct=52,
        )

        self.assertEqual(result.state, "MIXED")


if __name__ == "__main__":
    unittest.main()
