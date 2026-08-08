import unittest

from app.backend.composite_decision_details import build_composite_decision_details


def sample(coverage=100, confidence=90, health=75, fv_conf=85):
    return {
        "market": "GPW",
        "ticker": "TEST",
        "score": 80,
        "rating": "BUY",
        "coverage_pct": coverage,
        "confidence_pct": confidence,
        "available_components": 4,
        "total_components": 4,
        "components": [
            {"name": "VALUATION", "normalized_score": 85, "confidence_pct": fv_conf, "available": True},
            {"name": "FINANCIAL_HEALTH", "normalized_score": health, "confidence_pct": 85, "available": True},
            {"name": "GROWTH", "normalized_score": 80, "confidence_pct": 85, "available": True},
            {"name": "QUALITY", "normalized_score": 78, "confidence_pct": 85, "available": True},
        ],
        "diagnostics": [],
        "valuation_context": {
            "current_price": 100,
            "fair_value": 130,
            "confidence_pct": fv_conf,
            "source": "FAIR_VALUE_PROPOSAL",
        },
    }


class DecisionConfidenceIntegrationRC180VTests(unittest.TestCase):
    def test_details_expose_decision_confidence(self):
        result = build_composite_decision_details(
            sample(),
            priority_action="TOP_PICK",
            priority_reason="Test",
            queue_action="ANALYZE_NOW",
        )
        self.assertIn("decision_confidence_score", result)
        self.assertIn("decision_confidence_level", result)
        self.assertGreater(result["decision_confidence_score"], 0)

    def test_conviction_and_confidence_are_separate(self):
        result = build_composite_decision_details(
            sample(),
            priority_action="TOP_PICK",
            priority_reason="Test",
            queue_action="ANALYZE_NOW",
        )
        self.assertIn("conviction_score", result)
        self.assertIn("decision_confidence_score", result)
        self.assertNotEqual(result["conviction_score"], result["decision_confidence_score"])

    def test_data_quality_guard_still_wins(self):
        result = build_composite_decision_details(
            sample(coverage=40, confidence=35),
            priority_action="TOP_PICK",
            priority_reason="Test",
            queue_action="ANALYZE_NOW",
        )
        self.assertEqual(result["priority_action"], "WAIT")
        self.assertEqual(result["queue_action"], "MONITOR")
        self.assertLessEqual(result["decision_confidence_score"], 35)

    def test_hard_avoid_can_still_have_high_decision_confidence(self):
        result = build_composite_decision_details(
            sample(health=20),
            priority_action="TOP_PICK",
            priority_reason="Test",
            queue_action="ANALYZE_NOW",
        )
        self.assertEqual(result["priority_action"], "AVOID")
        self.assertEqual(result["queue_action"], "SKIP")
        self.assertGreater(result["decision_confidence_score"], 50)


if __name__ == "__main__":
    unittest.main()
