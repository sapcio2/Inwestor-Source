import unittest

from app.backend.financial_growth import _cagr, _pct_change, _trend, _consecutive_growth


class FinancialGrowthEngineRC170eTests(unittest.TestCase):
    def test_percent_change(self):
        self.assertAlmostEqual(_pct_change(120, 100), 20.0)
        self.assertAlmostEqual(_pct_change(80, 100), -20.0)
        self.assertIsNone(_pct_change(100, 0))
        self.assertIsNone(_pct_change(None, 100))

    def test_cagr(self):
        self.assertAlmostEqual(_cagr(133.1, 100.0, 3), 10.0, places=4)
        self.assertIsNone(_cagr(-10, 100, 3))
        self.assertIsNone(_cagr(100, 0, 3))

    def test_trend_and_growth_streak(self):
        self.assertEqual(_trend([100, 110, 120, 130]), "UP")
        self.assertEqual(_trend([130, 120, 110, 100]), "DOWN")
        self.assertEqual(_trend([100, 102, 98, 101]), "SIDEWAYS")
        self.assertEqual(_consecutive_growth([100, 105, 110, 115]), 3)
        self.assertEqual(_consecutive_growth([100, 110, 105, 108]), 1)


if __name__ == "__main__":
    unittest.main()
