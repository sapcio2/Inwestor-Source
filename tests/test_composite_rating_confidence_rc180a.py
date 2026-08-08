import unittest

from app.backend.composite_rating import composite_rating


class CompositeRatingConfidenceRC180aTests(unittest.TestCase):
    def test_confidence_averages_available_component_confidence(self):
        result = composite_rating(
            valuation={"score": 80, "confidence_pct": 90},
            financial_health={"score": 70, "confidence_pct": 70},
        )
        self.assertEqual(result["confidence_pct"], 80.0)

    def test_confidence_falls_back_to_coverage_when_missing(self):
        result = composite_rating(
            valuation={"score": 80},
            financial_health={"score": 70},
        )
        self.assertEqual(result["confidence_pct"], 60.0)

    def test_scores_are_clamped(self):
        result = composite_rating(
            valuation={"score": 120},
            financial_health={"score": -10},
            growth={"score": 50},
            quality={"score": 50},
        )
        components = {item["name"]: item for item in result["components"]}
        self.assertEqual(components["VALUATION"]["normalized_score"], 100.0)
        self.assertEqual(components["FINANCIAL_HEALTH"]["normalized_score"], 0.0)


if __name__ == "__main__":
    unittest.main()
