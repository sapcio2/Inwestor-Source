from pathlib import Path
import unittest

class DecisionEvidenceWebContractTests(unittest.TestCase):
    def test_new_view_module_exists(self):
        text = Path("app/frontend/decision_evidence_view.js").read_text(encoding="utf-8")
        self.assertIn("export function renderDecisionEvidence", text)
        for token in ("positive_evidence","negative_evidence","neutral_evidence","missing_evidence","portfolio_constraint","market_breadth_state"):
            self.assertIn(token, text)

    def test_app_imports_and_calls_evidence_renderer(self):
        text = Path("app/frontend/app.js").read_text(encoding="utf-8")
        self.assertIn('import { renderDecisionEvidence } from "./decision_evidence_view.js";', text)
        self.assertIn("renderCompositeDecisionDetails(root, data);", text)
        self.assertIn("renderDecisionEvidence(root, data);", text)

if __name__ == "__main__":
    unittest.main()
