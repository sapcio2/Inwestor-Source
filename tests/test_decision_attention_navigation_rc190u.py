import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
JS = (ROOT / "app/frontend/composite_decision_details.js").read_text(encoding="utf-8")
APP = (ROOT / "app/frontend/app.js").read_text(encoding="utf-8")
CSS = (ROOT / "app/frontend/styles.css").read_text(encoding="utf-8")

class T(unittest.TestCase):
    def test_details_button_for_active_states(self):
        self.assertIn('signal.level === "WATCH" || signal.level === "WARNING"', JS)
        self.assertIn("data-show-decision-attention-details", JS)
        self.assertIn("Pokaż szczegóły", JS)

    def test_focus_helper_exists(self):
        self.assertIn("function focusDecisionAttentionDetails(button)", APP)

    def test_navigation_opens_diagnostics_and_monitoring(self):
        self.assertIn(".decision-details__diagnostics", APP)
        self.assertIn('[data-diagnostic-group="monitoring"]', APP)
        self.assertIn("diagnostics.open = true", APP)
        self.assertIn("monitoringGroup.open = true", APP)

    def test_navigation_targets_alert_or_timeline(self):
        self.assertIn("[data-decision-timeline-alert]", APP)
        self.assertIn("[data-unified-decision-history]", APP)
        self.assertIn("scrollIntoView", APP)

    def test_focus_styles_exist(self):
        self.assertIn(".decision-attention-compact__details {", CSS)
        self.assertIn(".decision-attention-focus {", CSS)

if __name__ == "__main__":
    unittest.main()
