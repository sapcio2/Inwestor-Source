from pathlib import Path
import unittest

class DividendsCompanyColumnWidthRC1150aFix3Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.css = Path("app/frontend/styles.css").read_text(encoding="utf-8")

    def test_ticker_width(self):
        self.assertIn(
            "#transactions-dividends-panel .dividends-table td:nth-child(3) { width: 11.6%; }",
            self.css,
        )

    def test_company_width_reduced_twenty_percent(self):
        self.assertIn(
            "#transactions-dividends-panel .dividends-table td:nth-child(4) { width: 14.4%; }",
            self.css,
        )

    def test_following_columns_unchanged(self):
        for n, width in ((5, "13%"), (6, "13%"), (7, "13%"), (8, "7%")):
            self.assertIn(
                f"#transactions-dividends-panel .dividends-table td:nth-child({n}) {{ width: {width}; }}",
                self.css,
            )

if __name__ == "__main__":
    unittest.main()
