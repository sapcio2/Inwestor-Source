from pathlib import Path
import unittest


class FrontendActionPlanContractTests(unittest.TestCase):
    def setUp(self):
        self.javascript = Path(
            "app/frontend/decision_center.js"
        ).read_text(encoding="utf-8")
        self.styles = Path(
            "app/frontend/styles.css"
        ).read_text(encoding="utf-8")

    def test_frontend_renders_action_plan_from_api_contract(self):
        self.assertIn(
            "renderActionPlan(plan)",
            self.javascript,
        )
        self.assertIn(
            "this.report?.action_plan",
            self.javascript,
        )

        for field in (
            "suggested_quantity",
            "estimated_cost",
            "entry_from",
            "entry_to",
            "max_entry",
            "stop_loss",
            "take_profit",
            "buy_strength",
            "confidence",
            "priority",
        ):
            with self.subTest(field=field):
                self.assertIn(field, self.javascript)

    def test_frontend_supports_all_action_plan_statuses(self):
        for status in (
            "READY",
            "WATCH",
            "INCOMPLETE",
            "BLOCKED",
        ):
            with self.subTest(status=status):
                self.assertIn(status, self.javascript)

    def test_action_plan_styles_are_present(self):
        for selector in (
            ".decision-center-action-plan",
            ".decision-center-action-plan-grid",
            ".action-plan-ready",
            ".action-plan-watch",
            ".action-plan-incomplete",
            ".action-plan-blocked",
        ):
            with self.subTest(selector=selector):
                self.assertIn(selector, self.styles)


if __name__ == "__main__":
    unittest.main()
