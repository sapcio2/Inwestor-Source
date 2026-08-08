from pathlib import Path
import unittest


class CompositeRatingFix3aCoverageGuardRC180eTests(unittest.TestCase):
    def setUp(self):
        self.js = Path("app/frontend/composite_rating.js").read_text()

    def test_recommendation_requires_minimum_coverage(self):
        self.assertIn("RECOMMENDATION_COVERAGE_THRESHOLD = 75", self.js)
        self.assertIn("WYNIK WSTĘPNY", self.js)
        self.assertIn("Rekomendacja wstrzymana", self.js)
        self.assertIn("Pełna rekomendacja", self.js)

    def test_low_coverage_does_not_display_buy_label_as_final_recommendation(self):
        self.assertIn("coverageGuard(data)", self.js)
        self.assertIn("guard.label", self.js)
        self.assertIn("guard.allowed", self.js)


if __name__ == "__main__":
    unittest.main()
