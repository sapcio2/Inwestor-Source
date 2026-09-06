from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]


class ReportNotificationsWebRC13bTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.index = (ROOT / "app/frontend/index.html").read_text()
        cls.app = (ROOT / "app/frontend/app.js").read_text()
        cls.css = (ROOT / "app/frontend/styles.css").read_text()

    def test_notification_strip_exists(self):
        self.assertIn('id="dashboard-report-notifications"', self.index)
        self.assertIn("function renderDashboardReportNotifications(", self.app)

    def test_only_confirmed_upcoming_reports_are_notified(self):
        self.assertIn("days >= 0 && days <= 3", self.app)
        self.assertIn("item?.missing_date", self.app)
        self.assertIn("Potwierdzony termin publikacji.", self.app)

    def test_results_require_actual_financial_statement(self):
        self.assertIn("item?.has_financial_statement", self.app)
        self.assertIn("days >= -30", self.app)
        self.assertIn("NOWE WYNIKI", self.app)

    def test_no_predicted_dates(self):
        lower = self.app.lower()
        self.assertNotIn("przewidywany termin", lower)
        self.assertNotIn("szacowany termin", lower)
        self.assertNotIn("estimated report date", lower)

    def test_styles_exist(self):
        self.assertIn("RC1.3b — report notifications Web", self.css)
        self.assertIn(".dashboard-report-notification-upcoming", self.css)
        self.assertIn(".dashboard-report-notification-results", self.css)


if __name__ == "__main__":
    unittest.main()
