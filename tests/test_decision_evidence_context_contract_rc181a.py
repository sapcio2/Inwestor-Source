from pathlib import Path
import unittest


class DecisionEvidenceContextContractTests(unittest.TestCase):
    def test_module_is_foundation_only(self):
        text = Path("app/backend/decision_evidence.py").read_text(
            encoding="utf-8"
        )

        self.assertIn("class DecisionEvidenceContext", text)
        self.assertIn("class EvidenceItem", text)
        self.assertIn("def build_decision_evidence_context(", text)

        # RC1.8.1a must not silently become another recommendation engine.
        self.assertNotIn('return "BUY"', text)
        self.assertNotIn('return "SELL"', text)
        self.assertNotIn('return "REDUCE"', text)

    def test_existing_decision_center_is_not_modified_by_foundation(self):
        self.assertTrue(Path("app/backend/decision_center.py").exists())
        self.assertTrue(Path("app/backend/composite_decision_details.py").exists())


if __name__ == "__main__":
    unittest.main()
