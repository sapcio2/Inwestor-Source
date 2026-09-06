from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]

class ReportCenterRC10bFix1Tests(unittest.TestCase):
    def setUp(self):
        self.css = (ROOT / "app/frontend/styles.css").read_text(encoding="utf-8")
        self.js = (ROOT / "app/frontend/portfolio_performance.js").read_text(encoding="utf-8")

    def test_dividend_center_honors_hidden_attribute(self):
        self.assertIn(
            ".portfolio-dividend-center-panel[hidden] { display:none; }",
            self.css,
        )

    def test_report_center_honors_hidden_attribute(self):
        self.assertIn(
            ".portfolio-report-center-panel[hidden] { display:none; }",
            self.css,
        )

    def test_switcher_toggles_both_special_panels(self):
        self.assertIn(
            "if (dividendCenterPanel) dividendCenterPanel.hidden = !dividends;",
            self.js,
        )
        self.assertIn(
            "if (reportCenterPanel) reportCenterPanel.hidden = !reports;",
            self.js,
        )

if __name__ == "__main__":
    unittest.main()
