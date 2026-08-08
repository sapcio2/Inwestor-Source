import unittest

from app.backend.composite_rating import composite_rating


class CompositeRatingWeightingRC180aTests(unittest.TestCase):
    def test_effective_weights_are_renormalized(self):
        result = composite_rating(
            valuation={"score": 100},
            growth={"score": 50},
        )
        components = {item["name"]: item for item in result["components"]}
        self.assertAlmostEqual(
            components["VALUATION"]["effective_weight"],
            0.6,
            places=6,
        )
        self.assertAlmostEqual(
            components["GROWTH"]["effective_weight"],
            0.4,
            places=6,
        )
        self.assertEqual(result["score"], 80.0)

    def test_custom_weights_are_supported(self):
        result = composite_rating(
            valuation={"score": 100},
            financial_health={"score": 0},
            growth={"score": 50},
            quality={"score": 50},
            weights={
                "VALUATION": 0.50,
                "FINANCIAL_HEALTH": 0.20,
                "GROWTH": 0.15,
                "QUALITY": 0.15,
            },
        )
        self.assertEqual(result["score"], 65.0)

    def test_unknown_weight_is_rejected(self):
        with self.assertRaises(ValueError):
            composite_rating(
                valuation={"score": 80},
                weights={"MAGIC": 1.0},
            )

    def test_negative_weight_is_rejected(self):
        with self.assertRaises(ValueError):
            composite_rating(
                valuation={"score": 80},
                weights={"VALUATION": -0.1},
            )


if __name__ == "__main__":
    unittest.main()
