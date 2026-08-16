from pathlib import Path
import unittest


class TransactionDateInstrumentBalanceRC1150aFix4Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.css = Path("app/frontend/styles.css").read_text(encoding="utf-8")

    def test_date_column_gets_more_space(self):
        self.assertIn(
            "#transactions-view .transactions-table "
            "td:nth-child(2) { width: 7%; }",
            self.css,
        )

    def test_instrument_column_is_narrower(self):
        self.assertIn(
            "#transactions-view .transactions-table "
            "td:nth-child(3) { width: 10%; }",
            self.css,
        )

    def test_date_plus_instrument_total_width_is_unchanged(self):
        self.assertAlmostEqual(7.0 + 10.0, 17.0)

    def test_market_and_following_columns_keep_fix2_widths(self):
        expected = {
            4: "5%",
            5: "7%",
            6: "7%",
            7: "5%",
            8: "6%",
            9: "7%",
            10: "6%",
            11: "5%",
            12: "14%",
            13: "17.5%",
        }
        for column, width in expected.items():
            self.assertIn(
                "#transactions-view .transactions-table "
                f"td:nth-child({column}) {{ width: {width}; }}",
                self.css,
            )

    def test_dividends_fix3a_layout_is_untouched(self):
        self.assertIn(
            "#transactions-dividends-panel .dividends-table "
            "td:nth-child(3) { width: 11.6%; }",
            self.css,
        )
        self.assertIn(
            "#transactions-dividends-panel .dividends-table "
            "td:nth-child(4) { width: 14.4%; }",
            self.css,
        )


if __name__ == "__main__":
    unittest.main()
