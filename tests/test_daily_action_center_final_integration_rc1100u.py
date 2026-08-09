import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DETAILS = (ROOT / "app/frontend/composite_decision_details.js").read_text(encoding="utf-8")
APP = (ROOT / "app/frontend/app.js").read_text(encoding="utf-8")
CSS = (ROOT / "app/frontend/styles.css").read_text(encoding="utf-8")


class DailyActionCenterFinalIntegrationRC1100uTests(unittest.TestCase):
    def test_daily_action_center_foundation_and_ranking_contract(self):
        for token in (
            "daily-action",
            "renderDailyActionRanking",
            "Priorytety dnia",
        ):
            self.assertIn(token, DETAILS)

    def test_readiness_pipeline_contract(self):
        for token in (
            "dailyActionDataReadiness",
            "dailyActionReadinessExplanation",
            "dailyActionReadinessAttentionSignal",
            "renderDailyActionReadinessAttentionSignal",
        ):
            self.assertIn(token, DETAILS)

    def test_readiness_navigation_pipeline_contract(self):
        for token in (
            "resolveDailyActionReadinessFocusTarget",
            "focusDailyActionReadiness",
            "readinessFocusGuidanceForTarget",
            "attachReadinessFocusGuidance",
            "[data-open-daily-action-readiness]",
        ):
            self.assertIn(token, APP)

    def test_specific_problem_focus_contract(self):
        for token in (
            '[data-gap-level="NONE"]',
            '[data-gap-level="PARTIAL"]',
            '[data-coverage-trust="LOW"]',
            '[data-daily-action-readiness]',
        ):
            self.assertIn(token, APP)

    def test_context_guidance_labels_contract(self):
        for token in (
            'label: "BRAK HISTORII"',
            'label: "CZĘŚCIOWA HISTORIA"',
            'label: "NISKI TRUST"',
            'label: "GOTOWOŚĆ DANYCH"',
        ):
            self.assertIn(token, APP)

    def test_attention_signal_labels_contract(self):
        for token in ("OK", "SPRAWDŹ", "OGRANICZONE"):
            self.assertIn(token, DETAILS)

    def test_visual_contract(self):
        for token in (
            ".daily-action-readiness-signal",
            ".daily-action-readiness-focus",
            ".daily-action-readiness-focus-guidance",
        ):
            self.assertIn(token, CSS)


if __name__ == "__main__":
    unittest.main()
