import unittest
from app.backend.schemas import CompositeDecisionDetailsResponse, DecisionEvidenceItemResponse

class DecisionEvidenceIntegrationSchemaTests(unittest.TestCase):
    def test_evidence_item_schema(self):
        item = DecisionEvidenceItemResponse.model_validate({
            "code": "VALUATION",
            "category": "VALUATION",
            "label": "Wycena / Fair Value",
            "value": 78.0,
            "confidence_pct": 80.0,
            "available": True,
            "direction": "POSITIVE",
            "reason": "Test",
        })
        self.assertEqual(item.direction, "POSITIVE")

    def test_details_schema_has_evidence_fields(self):
        fields = CompositeDecisionDetailsResponse.model_fields
        for name in (
            "evidence_quality", "positive_evidence", "negative_evidence",
            "neutral_evidence", "missing_evidence", "portfolio_constraint",
            "portfolio_constraint_reason", "market_state", "market_breadth_state",
        ):
            self.assertIn(name, fields)

if __name__ == "__main__":
    unittest.main()
