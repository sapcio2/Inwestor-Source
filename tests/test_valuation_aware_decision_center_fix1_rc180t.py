import unittest

from app.backend.composite_decision_details import build_composite_decision_details


def sample(current_price, fair_value, confidence=70):
    return {
        "market": "GPW",
        "ticker": "TEST",
        "score": 70,
        "rating": "BUY",
        "coverage_pct": 100,
        "confidence_pct": 80,
        "available_components": 4,
        "total_components": 4,
        "components": [
            {"name": "VALUATION", "normalized_score": 70, "confidence_pct": confidence, "available": True},
            {"name": "FINANCIAL_HEALTH", "normalized_score": 65, "confidence_pct": 80, "available": True},
            {"name": "GROWTH", "normalized_score": 60, "confidence_pct": 80, "available": True},
            {"name": "QUALITY", "normalized_score": 65, "confidence_pct": 80, "available": True},
        ],
        "diagnostics": [],
        "valuation_context": {
            "current_price": current_price,
            "fair_value": fair_value,
            "confidence_pct": confidence,
            "source": "FAIR_VALUE_PROPOSAL",
        },
    }


class ValuationAwareDecisionCenterFix1Tests(unittest.TestCase):
    def build(self, payload):
        return build_composite_decision_details(
            payload,
            priority_action="TOP_PICK",
            priority_reason="Test",
            queue_action="ANALYZE_NOW",
        )

    def test_undervalued(self):
        result = self.build(sample(100, 130))
        self.assertEqual(result["valuation_signal"], "UNDERVALUED")
        self.assertEqual(result["valuation_potential_pct"], 30.0)

    def test_fair(self):
        result = self.build(sample(100, 108))
        self.assertEqual(result["valuation_signal"], "FAIR")

    def test_overvalued(self):
        result = self.build(sample(100, 80))
        self.assertEqual(result["valuation_signal"], "OVERVALUED")
        self.assertEqual(result["valuation_potential_pct"], -20.0)

    def test_missing_is_safe(self):
        result = self.build(sample(None, None))
        self.assertEqual(result["valuation_signal"], "UNKNOWN")
        self.assertIsNone(result["valuation_potential_pct"])

    def test_guard_remains_superior(self):
        payload = sample(100, 160)
        payload["coverage_pct"] = 40
        payload["confidence_pct"] = 35
        result = self.build(payload)
        self.assertEqual(result["priority_action"], "WAIT")
        self.assertEqual(result["queue_action"], "MONITOR")
        self.assertEqual(result["valuation_signal"], "UNDERVALUED")


if __name__ == "__main__":
    unittest.main()
