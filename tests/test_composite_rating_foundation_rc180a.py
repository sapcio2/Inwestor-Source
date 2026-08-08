import unittest

from app.backend.composite_rating import (
    DEFAULT_COMPONENT_WEIGHTS,
    composite_rating,
    investment_rating,
    normalize_upside_pct,
)


class CompositeRatingFoundationRC180aTests(unittest.TestCase):
    def test_default_weights_sum_to_one(self):
        self.assertAlmostEqual(sum(DEFAULT_COMPONENT_WEIGHTS.values()), 1.0)

    def test_complete_composite_score(self):
        result = composite_rating(
            valuation={"score": 80, "confidence_pct": 90, "source": "FAIR_VALUE"},
            financial_health={"score": 90, "confidence_pct": 100, "source": "FINANCIAL_HEALTH"},
            growth={"score": 70, "confidence_pct": 80, "source": "GROWTH"},
            quality={"score": 60, "confidence_pct": 70, "source": "QUALITY"},
        )
        expected = 80 * .30 + 90 * .30 + 70 * .20 + 60 * .20
        self.assertEqual(result["score"], round(expected, 1))
        self.assertEqual(result["coverage_pct"], 100.0)
        self.assertTrue(result["complete"])
        self.assertEqual(result["available_components"], 4)

    def test_missing_component_is_not_treated_as_zero(self):
        result = composite_rating(
            valuation={"score": 80},
            financial_health={"score": 80},
        )
        self.assertEqual(result["score"], 80.0)
        self.assertEqual(result["coverage_pct"], 60.0)
        self.assertFalse(result["complete"])
        self.assertEqual(result["available_components"], 2)

    def test_rating_boundaries(self):
        self.assertEqual(investment_rating(90), "STRONG_BUY")
        self.assertEqual(investment_rating(75), "BUY")
        self.assertEqual(investment_rating(55), "HOLD")
        self.assertEqual(investment_rating(35), "REDUCE")
        self.assertEqual(investment_rating(10), "SELL")
        self.assertEqual(investment_rating(None), "INCOMPLETE")

    def test_valuation_upside_normalization(self):
        self.assertEqual(normalize_upside_pct(50), 100.0)
        self.assertEqual(normalize_upside_pct(0), 50.0)
        self.assertEqual(normalize_upside_pct(-50), 0.0)
        self.assertEqual(normalize_upside_pct(120), 100.0)


if __name__ == "__main__":
    unittest.main()
