from pathlib import Path
import unittest


class AIAdvisorDecisionCardStylesTests(unittest.TestCase):
    def test_decision_card_styles_are_present(self):
        source = Path(
            "app/frontend/ai_advisor_decision.css"
        ).read_text(encoding="utf-8")

        for token in (
            ".ai-advisor-decision-card",
            ".ai-advisor-decision-buy",
            ".ai-advisor-decision-wait",
            ".ai-advisor-decision-stop",
            ".ai-advisor-decision-metrics",
        ):
            self.assertIn(token, source)


if __name__ == "__main__":
    unittest.main()
