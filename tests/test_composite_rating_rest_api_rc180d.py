import sqlite3
import unittest
from unittest.mock import patch
from app.api.internal import InwestorAPI

class CompositeRatingRestAPIRC180dTests(unittest.TestCase):
    def test_internal_api_delegates_to_service(self):
        c = sqlite3.connect(":memory:")
        c.row_factory = sqlite3.Row
        api = InwestorAPI(connection=c)
        expected = {
            "market":"GPW","ticker":"PZU","score":78.0,"rating":"BUY",
            "coverage_pct":100.0,"confidence_pct":90.0,"complete":True,
            "available_components":4,"total_components":4,"components":[],
            "weights":{"VALUATION":0.3,"FINANCIAL_HEALTH":0.3,"GROWTH":0.2,"QUALITY":0.2},
            "errors":[],
            "engine_status":{"valuation":True,"financial_health":True,"growth":True,
                             "piotroski":True,"altman":True,"beneish":True,"ratios":True},
        }
        try:
            with patch("app.api.internal.composite_rating_service", return_value=expected) as mocked:
                result = api.market_intelligence_composite_rating(market="GPW", ticker="PZU")
            self.assertEqual(result, expected)
            mocked.assert_called_once_with(c, market="GPW", ticker="PZU")
        finally:
            api.close()

if __name__ == "__main__":
    unittest.main()
