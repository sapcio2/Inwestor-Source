import unittest

from app.backend.composite_decision_details import build_composite_decision_details


def composite_payload():
    return {
        "market": "GPW",
        "ticker": "GPP",
        "score": 74.0,
        "rating": "HOLD",
        "coverage_pct": 100.0,
        "confidence_pct": 82.0,
        "available_components": 4,
        "total_components": 4,
        "valuation_context": {
            "current_price": 54.0,
            "fair_value": 63.0,
            "confidence_pct": 80.0,
            "source": "TEST",
        },
        "components": [
            {"name": "VALUATION", "normalized_score": 78.0, "confidence_pct": 80.0, "available": True},
            {"name": "FINANCIAL_HEALTH", "normalized_score": 70.0, "confidence_pct": 85.0, "available": True},
            {"name": "GROWTH", "normalized_score": 58.0, "confidence_pct": 75.0, "available": True},
            {"name": "QUALITY", "normalized_score": 35.0, "confidence_pct": 70.0, "available": True},
        ],
        "diagnostics": [],
    }


class DecisionEvidenceIntegrationTests(unittest.TestCase):
    def test_details_expose_evidence_without_changing_priority(self):
        result = build_composite_decision_details(
            composite_payload(),
            priority_action="WATCH",
            priority_reason="Test priority",
            queue_action="REVIEW",
            market_context={
                "market_phase": "BULLISH",
                "breadth": {"state": "BROAD_STRENGTH"},
            },
            portfolio_context={
                "portfolio_constraint": "OVERWEIGHT",
                "portfolio_constraint_reason": "Pozycja przekracza limit.",
            },
        )
        self.assertEqual(result["priority_action"], "WATCH")
        self.assertEqual(result["queue_action"], "REVIEW")
        self.assertEqual(result["evidence_quality"], "HIGH")
        self.assertEqual(result["portfolio_constraint"], "OVERWEIGHT")
        self.assertEqual(result["market_state"], "BULLISH")
        self.assertEqual(result["market_breadth_state"], "BROAD_STRENGTH")
        self.assertEqual([x["code"] for x in result["positive_evidence"]], ["VALUATION", "FINANCIAL_HEALTH"])
        self.assertEqual([x["code"] for x in result["neutral_evidence"]], ["GROWTH"])
        self.assertEqual([x["code"] for x in result["negative_evidence"]], ["QUALITY"])

    def test_missing_optional_context_is_explicit(self):
        result = build_composite_decision_details(
            composite_payload(),
            priority_action="WATCH",
            priority_reason="Test",
            queue_action="REVIEW",
        )
        self.assertEqual(result["portfolio_constraint"], "UNKNOWN")
        self.assertEqual(result["market_state"], "UNKNOWN")
        self.assertEqual(result["market_breadth_state"], "UNKNOWN")

    def test_evidence_does_not_override_existing_rating(self):
        result = build_composite_decision_details(
            composite_payload(),
            priority_action="WAIT",
            priority_reason="Test",
            queue_action="MONITOR",
        )
        self.assertEqual(result["rating"], "HOLD")
        self.assertEqual(result["priority_action"], "WAIT")
        self.assertEqual(result["queue_action"], "MONITOR")


if __name__ == "__main__":
    unittest.main()
