from pathlib import Path
import unittest


class CapitalPlanDecisionTestBaselineFix1RC1180dTests(unittest.TestCase):
    def test_rc1180c_test_accepts_read_only_decision_context(self):
        source = Path(
            "tests/test_web_capital_plan_ui_rc1180c.py"
        ).read_text(encoding="utf-8")

        self.assertIn(
            'cpRequest("/api/v1/decision-center")',
            source,
        )
        self.assertNotIn(
            'self.assertNotIn("/decision",source)',
            source,
        )
        self.assertIn(
            'self.assertNotIn("recordCompositeDecisionRecheck",source)',
            source,
        )

    def test_application_remains_read_only(self):
        source = Path(
            "app/frontend/capital_plan.js"
        ).read_text(encoding="utf-8")

        self.assertIn(
            'cpRequest("/api/v1/decision-center")',
            source,
        )
        self.assertNotIn('method:"POST"', source)
        self.assertNotIn('method: "POST"', source)
        self.assertNotIn("recordCompositeDecisionRecheck", source)
        self.assertNotIn("placeOrder", source)
        self.assertNotIn("executeOrder", source)


if __name__ == "__main__":
    unittest.main()
