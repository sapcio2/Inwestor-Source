from pathlib import Path
import unittest


class FrontendAdvisorActionPlanContractTests(unittest.TestCase):
    def test_action_plan_is_rendered(self):
        source = Path(
            "app/frontend/ai_advisor.js"
        ).read_text(encoding="utf-8")

        for token in (
            "renderActionPlan",
            "action_plan_steps",
            "ai-advisor-action-plan",
            "Plan działania",
        ):
            self.assertIn(token, source)

    def test_action_plan_styles_are_present(self):
        source = Path(
            "app/frontend/ai_advisor_decision.css"
        ).read_text(encoding="utf-8")

        self.assertIn(".ai-advisor-action-plan", source)


if __name__ == "__main__":
    unittest.main()
