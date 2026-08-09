import unittest
from pathlib import Path


class FinalDecisionQualityContractRC181lTests(unittest.TestCase):
    def test_backend_contract(self):
        module = Path("app/backend/decision_final_quality.py").read_text(encoding="utf-8")
        details = Path("app/backend/composite_decision_details.py").read_text(encoding="utf-8")
        schema = Path("app/backend/schemas.py").read_text(encoding="utf-8")
        self.assertIn("def evaluate_final_decision_quality", module)
        self.assertIn('"final_decision_quality_status"', module)
        self.assertIn('"final_decision_contradictions"', module)
        self.assertNotIn('result["priority_action"]', module)
        self.assertIn("evaluate_final_decision_quality(", details)
        self.assertIn('final_quality["final_decision_quality_status"]', details)
        self.assertIn('final_decision_quality_status: str = "CAUTION"', schema)
        self.assertIn("final_decision_risk_flags: list[str] = []", schema)

    def test_web_contract(self):
        web = Path("app/frontend/composite_decision_details.js").read_text(encoding="utf-8")
        self.assertIn("Final Decision Quality", web)
        self.assertIn("final_decision_quality_status", web)
        self.assertIn("final_decision_contradictions", web)
        self.assertIn("final_decision_risk_flags", web)
        self.assertIn("final_decision_quality_recommendation", web)


if __name__ == "__main__":
    unittest.main()
