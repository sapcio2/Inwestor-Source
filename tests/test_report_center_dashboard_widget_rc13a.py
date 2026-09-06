from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]


class ReportCenterDashboardWidgetRC13aTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.index = (ROOT / "app/frontend/index.html").read_text()
        cls.app = (ROOT / "app/frontend/app.js").read_text()
        cls.css = (ROOT / "app/frontend/styles.css").read_text()

    def test_widget_exists_on_dashboard(self):
        self.assertIn('class="card dashboard-report-widget"', self.index)
        self.assertIn('id="dashboard-report-widget-body"', self.index)
        self.assertIn('id="dashboard-report-open"', self.index)

    def test_widget_reuses_private_report_center_endpoint(self):
        self.assertIn('/api/v1/portfolio/reports/calendar', self.app)
        self.assertIn('Boolean(item?.mine)', self.app)
        self.assertIn('state.dashboardReports', self.app)

    def test_widget_shows_confirmed_upcoming_and_real_results_only(self):
        self.assertIn('potwierdzony termin raportu', self.app)
        self.assertIn('has_financial_statement', self.app)
        self.assertIn('Wyniki dostępne', self.app)
        self.assertNotIn('przewidywany termin raportu', self.app.lower())
        self.assertNotIn('szacowany termin raportu', self.app.lower())

    def test_widget_opens_existing_report_center(self):
        self.assertIn('[data-view-target="portfolio-view"]', self.app)
        self.assertIn('[data-portfolio-subview="reports"]', self.app)
        self.assertIn('dashboard-report-open', self.app)

    def test_widget_styles_exist(self):
        self.assertIn('RC1.3a — Report Center dashboard widget', self.css)
        self.assertIn('.dashboard-report-widget-body', self.css)
        self.assertIn('.dashboard-report-result', self.css)


if __name__ == "__main__":
    unittest.main()
