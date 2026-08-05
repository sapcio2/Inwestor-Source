from pathlib import Path
import unittest


class FrontendAdvisorExplainabilityContractTests(unittest.TestCase):
    def test_human_readable_explanation_is_rendered(self):
        source = Path(
            "app/frontend/ai_advisor.js"
        ).read_text(encoding="utf-8")

        for token in (
            "renderAdvisorExplainability",
            "advisor_explainability",
            "UZASADNIENIE AI",
            "Dlaczego decyzja ma podstawy?",
            "Co przemawia za ostrożnością?",
            "positive_reasons",
            "caution_reasons",
        ):
            self.assertIn(token, source)

    def test_explainability_styles_are_present(self):
        source = Path(
            "app/frontend/ai_advisor_decision.css"
        ).read_text(encoding="utf-8")

        for token in (
            ".ai-advisor-explainability-card",
            ".ai-advisor-explainability-columns",
            ".ai-advisor-explainability-positive",
            ".ai-advisor-explainability-caution",
        ):
            self.assertIn(token, source)


if __name__ == "__main__":
    unittest.main()
