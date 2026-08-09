import unittest
from pathlib import Path


class DecisionConfidenceEvidenceFairValueContractRC181kTests(unittest.TestCase):
    def test_backend_contract(self):
        confidence = Path("app/backend/decision_confidence.py").read_text(encoding="utf-8")
        details = Path("app/backend/composite_decision_details.py").read_text(encoding="utf-8")
        schema = Path("app/backend/schemas.py").read_text(encoding="utf-8")
        self.assertIn('evidence_quality: str = ""', confidence)
        alignment = Path("app/backend/decision_fair_value_alignment.py").read_text(encoding="utf-8")
        self.assertNotIn("priority_action", confidence)
        self.assertIn("def apply_fair_value_alignment", alignment)
        self.assertIn('"decision_confidence_valuation_alignment"', alignment)
        self.assertIn('evidence_quality=evidence_payload["evidence_quality"]', details)
        self.assertIn('valuation_signal=valuation_signal', details)
        self.assertIn('decision_confidence_valuation_alignment: str = "NEUTRAL"', schema)

    def test_web_exposes_alignment(self):
        web = Path("app/frontend/composite_decision_details.js").read_text(encoding="utf-8")
        self.assertIn("Fair Value vs decyzja", web)
        self.assertIn("decision_confidence_valuation_alignment", web)
        self.assertIn("evidence_quality", web)


if __name__ == "__main__":
    unittest.main()
