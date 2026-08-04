import unittest
from unittest.mock import MagicMock, patch

from app.services.fundamentals import _dividend_percent, fetch_fundamentals


class DividendYieldNormalizationTests(unittest.TestCase):
    def test_decimal_fraction_becomes_percent(self):
        self.assertAlmostEqual(_dividend_percent(0.0035), 0.35)

    def test_already_percent_value_is_preserved(self):
        self.assertAlmostEqual(_dividend_percent(0.35), 0.35)

    def test_regular_percent_value_is_preserved(self):
        self.assertAlmostEqual(_dividend_percent(3.5), 3.5)

    def test_apple_like_value_is_not_multiplied_again(self):
        ticker = MagicMock()
        ticker.info = {
            "dividendYield": 0.35,
            "sector": "Technology",
            "industry": "Consumer Electronics",
            "currency": "USD",
        }
        with patch("app.services.fundamentals.yf.Ticker",
                   return_value=ticker):
            result = fetch_fundamentals("AAPL")
        self.assertAlmostEqual(result["dividend_yield"], 0.35)


if __name__ == "__main__":
    unittest.main()
