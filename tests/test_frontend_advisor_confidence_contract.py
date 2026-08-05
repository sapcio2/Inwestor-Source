from pathlib import Path
import unittest


class FrontendAdvisorConfidenceContractTests(unittest.TestCase):
    def test_confidence_is_rendered(self):
        source = Path(
            "app/frontend/ai_advisor.js"
        ).read_text(encoding="utf-8")

        for token in (
            "renderAdvisorConfidence",
            "advisor_confidence",
            "Pewność decyzji",
            "Co wzmacnia decyzję?",
            "Co obniża pewność?",
            "role=\"progressbar\"",
        ):
            self.assertIn(token, source)

    def test_confidence_styles_are_present(self):
        source = Path(
            "app/frontend/ai_advisor_decision.css"
        ).read_text(encoding="utf-8")

        for token in (
            ".ai-advisor-confidence-card",
            ".ai-advisor-confidence-track",
            ".ai-advisor-confidence-positive",
            ".ai-advisor-confidence-negative",
        ):
            self.assertIn(token, source)


if __name__ == "__main__":
    unittest.main()
