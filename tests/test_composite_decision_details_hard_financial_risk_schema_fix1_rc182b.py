import unittest

from app.backend.schemas import CompositeDecisionDetailsResponse


class CompositeDecisionDetailsHardFinancialRiskSchemaFix1Tests(unittest.TestCase):
    def _required_payload(self):
        return {
            "market": "GPW",
            "ticker": "ABS",
            "rating": "BUY",
            "coverage_pct": 100.0,
            "confidence_pct": 75.0,
            "available_components": 4,
            "total_components": 4,
            "priority_action": "TOP_PICK",
            "priority_reason": "Test runtime response.",
            "queue_action": "ANALYZE_NOW",
            "components": [],
            "strengths": [],
            "weaknesses": [],
            "follow_up": [],
            "diagnostics": [],
            "automatic_trading": False,
        }

    def test_schema_declares_hard_financial_risk(self):
        self.assertIn(
            "hard_financial_risk",
            CompositeDecisionDetailsResponse.model_fields,
        )

    def test_runtime_payload_accepts_hard_financial_risk_false(self):
        payload = self._required_payload()
        payload["hard_financial_risk"] = False

        response = CompositeDecisionDetailsResponse.model_validate(payload)

        self.assertFalse(response.hard_financial_risk)

    def test_runtime_payload_accepts_hard_financial_risk_true(self):
        payload = self._required_payload()
        payload["hard_financial_risk"] = True

        response = CompositeDecisionDetailsResponse.model_validate(payload)

        self.assertTrue(response.hard_financial_risk)


if __name__ == "__main__":
    unittest.main()
