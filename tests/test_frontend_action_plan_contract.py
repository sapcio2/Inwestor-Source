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

    def test_professional_decision_card_structure_is_present(self):
        for marker in (
            "decision-card-pro-main",
            "decision-card-pro-order",
            "decision-card-pro-entry",
            "decision-card-pro-levels",
            "decision-card-pro-quality",
            "Dlaczego ten plan?",
            "Na co uważać?",
        ):
            with self.subTest(marker=marker):
                self.assertIn(marker, self.javascript)

        for selector in (
            ".decision-card-pro",
            ".decision-card-pro-main",
            ".decision-card-pro-levels",
            ".decision-card-pro-quality",
            ".decision-card-stop",
            ".decision-card-target",
        ):
            with self.subTest(selector=selector):
                self.assertIn(selector, self.styles)

    def test_professional_metrics_are_present(self):
        for marker in (
            "renderScoreBar(label, value, kind",
            "decision-score-meter",
            "decision-entry-range",
            "Ryzyko planu",
            "Ochrona kapitału",
            "Cel realizacji",
        ):
            with self.subTest(marker=marker):
                self.assertIn(marker, self.javascript)

        for selector in (
            ".decision-score-meter",
            ".decision-score-meter-track",
            ".decision-entry-range",
            ".decision-card-pro-risk",
        ):
            with self.subTest(selector=selector):
                self.assertIn(selector, self.styles)

    def test_valuation_foundation_is_rendered(self):
        for marker in (
            "Brak wyceny",
            "item.has_valuation",
            "fair_value_source",
            "valuation_confidence",
            "valuation_rating",
            "valuation_created_at",
            "Silnik wyceny",
            "Ręczna",
        ):
            with self.subTest(marker=marker):
                self.assertIn(marker, self.javascript)

    def test_action_plan_styles_are_present(self):
        for selector in (
            ".decision-center-action-plan",
            ".decision-card-pro",
            ".decision-card-pro-main",
            ".decision-card-pro-order",
            ".decision-card-pro-entry",
            ".decision-card-pro-levels",
            ".decision-card-pro-quality",
            ".action-plan-ready",
            ".action-plan-watch",
            ".action-plan-incomplete",
            ".action-plan-blocked",
        ):
            with self.subTest(selector=selector):
                self.assertIn(selector, self.styles)


if __name__ == "__main__":
    unittest.main()
