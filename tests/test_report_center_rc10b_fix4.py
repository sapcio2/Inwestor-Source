from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]


class ReportCenterRC10bFix4Tests(unittest.TestCase):
    def setUp(self):
        self.js = (ROOT / "app/frontend/report_center.js").read_text(encoding="utf-8")
        self.css = (ROOT / "app/frontend/styles.css").read_text(encoding="utf-8")

    def test_time_filter_active_state(self):
        self.assertIn("[data-report-center-filter]", self.js)
        self.assertIn("button.dataset.reportCenterFilter ===", self.js)
        self.assertIn('"aria-pressed"', self.js)

    def test_scope_active_state(self):
        self.assertIn("[data-report-center-scope]", self.js)
        self.assertIn("button.dataset.reportCenterScope ===", self.js)
        self.assertIn('"aria-pressed"', self.js)

    def test_active_style(self):
        self.assertIn(".report-center-tabs .button.is-active", self.css)
        self.assertIn('.report-center-tabs .button[aria-pressed="true"]', self.css)


if __name__ == "__main__":
    unittest.main()
