import unittest

from app.core.services.recommendation_level import (
    RecommendationLevel,
    normalize_recommendation_level,
)


class RecommendationLevelTests(unittest.TestCase):
    def test_constants(self):
        self.assertEqual(RecommendationLevel.BUY, "BUY")
        self.assertEqual(RecommendationLevel.WAIT, "WAIT")
        self.assertEqual(RecommendationLevel.STOP, "STOP")

    def test_normalize_known_values(self):
        self.assertEqual(
            normalize_recommendation_level("buy"),
            RecommendationLevel.BUY,
        )
        self.assertEqual(
            normalize_recommendation_level(" WAIT "),
            RecommendationLevel.WAIT,
        )
        self.assertEqual(
            normalize_recommendation_level("stop"),
            RecommendationLevel.STOP,
        )

    def test_empty_value_uses_default(self):
        self.assertEqual(
            normalize_recommendation_level(None),
            RecommendationLevel.WAIT,
        )

    def test_unknown_value_uses_default(self):
        self.assertEqual(
            normalize_recommendation_level("UNKNOWN"),
            RecommendationLevel.WAIT,
        )

    def test_custom_default(self):
        self.assertEqual(
            normalize_recommendation_level(
                "",
                default=RecommendationLevel.STOP,
            ),
            RecommendationLevel.STOP,
        )


if __name__ == "__main__":
    unittest.main()
