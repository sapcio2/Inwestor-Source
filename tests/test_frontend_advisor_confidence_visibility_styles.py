from pathlib import Path
import unittest


class FrontendAdvisorConfidenceVisibilityStylesTests(unittest.TestCase):
    def test_standalone_confidence_styles_are_present(self):
        source = Path(
            "app/frontend/ai_advisor_decision.css"
        ).read_text(encoding="utf-8")

        for token in (
            ".ai-advisor-confidence-card",
            "grid-column: 1 / -1",
            ".ai-advisor-confidence-missing",
        ):
            self.assertIn(token, source)


if __name__ == "__main__":
    unittest.main()
