from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]

class ReportCenterRC10bFix4ATests(unittest.TestCase):
    def setUp(self):
        self.js = (ROOT / "app/frontend/report_center.js").read_text(encoding="utf-8")
        self.css = (ROOT / "app/frontend/styles.css").read_text(encoding="utf-8")

    def test_filter_active_state_and_aria(self):
        self.assertIn("button.dataset.reportCenterFilter ===", self.js)
        self.assertIn("button.dataset.reportCenterFilter === this.filter", self.js)

    def test_scope_active_state_and_aria(self):
        self.assertIn("button.dataset.reportCenterScope ===", self.js)
        self.assertIn("button.dataset.reportCenterScope === this.scope", self.js)

    def test_two_aria_pressed_assignments_exist(self):
        self.assertGreaterEqual(self.js.count('"aria-pressed"'), 2)

    def test_active_css_exists(self):
        self.assertIn(".report-center-tabs .button.is-active", self.css)
        self.assertIn('.report-center-tabs .button[aria-pressed="true"]', self.css)

if __name__ == "__main__":
    unittest.main()
