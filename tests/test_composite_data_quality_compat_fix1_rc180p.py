import unittest

from app.backend.composite_rating_prioritization import classify_composite_priority


class CompositeDataQualityCompatibilityFix1Tests(unittest.TestCase):
    def test_insufficient_evidence_is_wait_not_avoid(self):
        action, reason = classify_composite_priority(
            {
                "score": 25.0,
                "coverage_pct": 40.0,
                "confidence_pct": 35.0,
                "quality_score": 20.0,
            }
        )
        self.assertEqual(action, "WAIT")
        self.assertTrue(reason)

    def test_genuinely_weak_but_well_covered_case_can_still_be_avoid(self):
        action, reason = classify_composite_priority(
            {
                "score": 25.0,
                "coverage_pct": 100.0,
                "confidence_pct": 80.0,
                "quality_score": 20.0,
            }
        )
        self.assertIn(action, {"WAIT", "AVOID"})
        self.assertTrue(reason)


if __name__ == "__main__":
    unittest.main()
