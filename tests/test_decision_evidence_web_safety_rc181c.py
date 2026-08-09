from pathlib import Path
import unittest

class DecisionEvidenceWebSafetyTests(unittest.TestCase):
    def test_view_is_explanatory_only(self):
        text = Path("app/frontend/decision_evidence_view.js").read_text(encoding="utf-8")
        self.assertIn("Evidence nie nadpisuje", text)
        for token in ("fetch(", "requestJson(", "submitOrder", "createOrder"):
            self.assertNotIn(token, text)

    def test_existing_composite_renderer_still_exists(self):
        self.assertTrue(Path("app/frontend/composite_decision_details.js").exists())

if __name__ == "__main__":
    unittest.main()
