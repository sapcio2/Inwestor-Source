import unittest
from app.backend.composite_rating_adapters import (
    valuation_component,
    financial_health_component,
    growth_component,
    quality_component,
)


class CompositeRatingAdaptersRC180bTests(unittest.TestCase):
    def test_valuation_from_fair_value_and_market_price(self):
        result = valuation_component({"fair_value": 120, "market_price": 100})
        self.assertEqual(result["score"], 70.0)

    def test_financial_health_score_is_preserved(self):
        result = financial_health_component({"score": 82, "coverage_pct": 90})
        self.assertEqual(result["score"], 82.0)
        self.assertEqual(result["confidence_pct"], 90)

    def test_growth_percentages_are_normalized(self):
        result = growth_component({
            "revenue_growth_pct": 10,
            "earnings_growth_pct": 20,
        })
        self.assertEqual(result["score"], 80.0)

    def test_piotroski_maps_zero_to_nine_into_zero_to_hundred(self):
        result = quality_component(piotroski={"f_score": 9})
        self.assertEqual(result["score"], 100.0)
        self.assertIn("PIOTROSKI", result["source"])


if __name__ == "__main__":
    unittest.main()
