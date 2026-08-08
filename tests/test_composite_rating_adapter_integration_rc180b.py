import unittest
from app.backend.composite_rating_adapters import composite_rating_from_engines


class CompositeRatingAdapterIntegrationRC180bTests(unittest.TestCase):
    def test_realistic_payloads_feed_composite_engine(self):
        result = composite_rating_from_engines(
            valuation={"fair_value": 130, "market_price": 100, "source": "DCF"},
            financial_health={"score": 80, "coverage_pct": 100},
            growth={"growth_score": 70},
            piotroski={"f_score": 7},
            altman={"zone": "SAFE"},
            beneish={"risk": "LOW"},
        )
        self.assertEqual(result["coverage_pct"], 100.0)
        self.assertEqual(result["available_components"], 4)
        self.assertIsNotNone(result["score"])
        self.assertIn(result["rating"], {"STRONG_BUY", "BUY", "HOLD", "REDUCE", "SELL"})
        components = {x["name"]: x for x in result["components"]}
        self.assertEqual(components["VALUATION"]["source"], "DCF")
        self.assertIn("PIOTROSKI", components["QUALITY"]["source"])
        self.assertIn("Altman: SAFE", components["QUALITY"]["explanation"])
        self.assertIn("Beneish: LOW", components["QUALITY"]["explanation"])


if __name__ == "__main__":
    unittest.main()
