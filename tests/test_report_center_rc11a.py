from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]


class ReportCenterRC11aTests(unittest.TestCase):
    def setUp(self):
        self.report = (ROOT / "app/frontend/report_center.js").read_text(encoding="utf-8")
        self.styles = (ROOT / "app/frontend/styles.css").read_text(encoding="utf-8")

    def test_details_state_and_toggle_exist(self):
        self.assertIn("this.expandedReportKey = null", self.report)
        self.assertIn("toggleDetails(key)", self.report)
        self.assertIn('data-report-center-details="${esc(key)}"', self.report)
        self.assertIn('aria-expanded="${expanded ? "true" : "false"}"', self.report)

    def test_details_are_inline_and_reuse_calendar_payload(self):
        self.assertIn("renderDetailsRow(item, urgency)", self.report)
        self.assertIn('class="report-center-details-row"', self.report)
        self.assertIn('class="report-center-details-card"', self.report)
        self.assertIn("Źródło terminu", self.report)
        self.assertIn("Informacja źródłowa", self.report)

    def test_missing_date_is_not_invented(self):
        self.assertIn(
            "Inwestor nie posiada potwierdzonego terminu kolejnego raportu tej spółki.",
            self.report,
        )
        self.assertNotIn("Przewidywany termin", self.report)
        self.assertNotIn("Szacowany termin", self.report)

    def test_read_only_contract_is_preserved(self):
        self.assertIn("/api/v1/portfolio/reports/calendar", self.report)
        self.assertNotIn('method: "POST"', self.report)
        self.assertNotIn('method: "PUT"', self.report)
        self.assertNotIn('method: "DELETE"', self.report)

    def test_details_styles_exist(self):
        for selector in (
            ".report-center-info-cell",
            ".report-center-details-row",
            ".report-center-details-card",
            ".report-center-details-grid",
            ".report-center-details-caveat",
        ):
            self.assertIn(selector, self.styles)


if __name__ == "__main__":
    unittest.main()
