from pathlib import Path
import unittest


class DecisionEvidenceWebContractTests(unittest.TestCase):
    def test_app_imports_and_calls_evidence_renderer(self):
        text = Path("app/frontend/app.js").read_text(encoding="utf-8")

        self.assertIn(
            'import { renderDecisionEvidence } from "./decision_evidence_view.js";',
            text,
        )
        self.assertIn(
            "renderCompositeDecisionDetails(root, data, history);",
            text,
        )
        self.assertIn(
            "renderDecisionEvidence(root, data);",
            text,
        )


if __name__ == "__main__":
    unittest.main()
