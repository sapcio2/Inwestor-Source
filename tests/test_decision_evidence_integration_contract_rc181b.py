from pathlib import Path
import unittest

class DecisionEvidenceIntegrationContractTests(unittest.TestCase):
    def test_details_builder_calls_existing_evidence_foundation(self):
        text = Path("app/backend/composite_decision_details.py").read_text(encoding="utf-8")
        self.assertIn("build_decision_evidence_context", text)
        self.assertIn('"positive_evidence":', text)
        self.assertIn('"negative_evidence":', text)
        self.assertIn('"missing_evidence":', text)

    def test_integration_does_not_create_new_recommendation_engine(self):
        text = Path("app/backend/composite_decision_details.py").read_text(encoding="utf-8")
        self.assertNotIn('return "BUY"', text)
        self.assertNotIn('return "SELL"', text)
        self.assertNotIn('return "REDUCE"', text)

if __name__ == "__main__":
    unittest.main()
