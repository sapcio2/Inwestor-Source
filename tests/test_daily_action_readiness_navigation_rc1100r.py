import unittest
from pathlib import Path

R=Path(__file__).resolve().parents[1]
DETAILS=(R/"app/frontend/composite_decision_details.js").read_text(encoding="utf-8")
APP=(R/"app/frontend/app.js").read_text(encoding="utf-8")
CSS=(R/"app/frontend/styles.css").read_text(encoding="utf-8")

class T(unittest.TestCase):
    def test_ready_signal_stays_passive(self):
        self.assertIn('if (signal.status === "READY")', DETAILS)
        self.assertIn('<span class="daily-action-readiness-signal"', DETAILS)

    def test_verify_limited_signal_is_actionable(self):
        self.assertIn("data-open-daily-action-readiness", DETAILS)
        self.assertIn("daily-action-readiness-signal--action", DETAILS)

    def test_focus_helper_exists(self):
        self.assertIn("function focusDailyActionReadiness(sourceElement = null)", APP)
        self.assertIn('[data-daily-action-readiness]', APP)

    def test_click_delegation_exists(self):
        self.assertIn("[data-open-daily-action-readiness]", APP)
        self.assertIn("focusDailyActionReadiness(readinessButton);", APP)

    def test_styles_exist(self):
        self.assertIn(".daily-action-readiness-signal--action {", CSS)
        self.assertIn(".daily-action-readiness-focus {", CSS)

if __name__=="__main__":
    unittest.main()
