from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]

class ReportCenterRC10bTests(unittest.TestCase):
    def setUp(self):
        self.index = (ROOT / "app/frontend/index.html").read_text(encoding="utf-8")
        self.js = (ROOT / "app/frontend/report_center.js").read_text(encoding="utf-8")
        self.css = (ROOT / "app/frontend/styles.css").read_text(encoding="utf-8")

    def test_private_endpoint_preserved(self):
        self.assertIn("/api/v1/portfolio/reports/calendar", self.js)
        self.assertNotIn("/api/v1/dashboard/events", self.js)

    def test_context_filters(self):
        for value in ("mine", "portfolio", "watchlist"):
            self.assertIn(f'data-report-center-scope="{value}"', self.index)
        self.assertIn('this.scope = "all"', self.js)

    def test_horizon_filter(self):
        self.assertIn('id="report-center-horizon"', self.index)
        for value in ("7", "30", "90"):
            self.assertIn(f'value="{value}"', self.index)
        self.assertIn('this.horizon = "all"', self.js)

    def test_my_company_summary(self):
        for key in (
            "report-center-my-count",
            "report-center-week-count",
            "report-center-month-count",
        ):
            self.assertIn(key, self.index)
            self.assertIn(key, self.js)

    def test_urgency(self):
        self.assertIn(">Pilność<", self.index)
        self.assertIn("urgencyLabel", self.js)
        self.assertIn("report-center-urgency-now", self.css)
        self.assertIn("report-center-urgency-week", self.css)
        self.assertIn("report-center-urgency-month", self.css)

    def test_visible_counter(self):
        self.assertIn("report-center-visible-count", self.index)
        self.assertIn("report-center-visible-count", self.js)

    def test_readonly(self):
        for method in ('method: "POST"', 'method: "PUT"', 'method: "DELETE"'):
            self.assertNotIn(method, self.js)

if __name__ == "__main__":
    unittest.main()
