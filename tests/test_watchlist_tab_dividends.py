import unittest

from app.ui.watchlist_tab import WatchlistTab


class WatchlistTabDividendTests(unittest.TestCase):

    def test_dividend_columns_are_registered(self):
        expected_columns = (
            "dividend",
            "ex_date",
            "payment_date",
        )

        for column in expected_columns:
            self.assertIn(column, WatchlistTab.COLUMNS)

        self.assertEqual(
            len(WatchlistTab.COLUMNS),
            len(WatchlistTab.HEADINGS),
        )

    def test_dividend_headings_are_visible(self):
        self.assertIn("Dywidenda %", WatchlistTab.HEADINGS)
        self.assertIn("Ex-Day", WatchlistTab.HEADINGS)
        self.assertIn("Wypłata", WatchlistTab.HEADINGS)

    def test_dividend_yield_formatting(self):
        self.assertEqual(
            WatchlistTab._format_dividend_yield(7.92),
            "7.92%",
        )
        self.assertEqual(
            WatchlistTab._format_dividend_yield(0.0),
            "0.00%",
        )
        self.assertEqual(
            WatchlistTab._format_dividend_yield(None),
            "—",
        )

    def test_dividend_date_formatting(self):
        self.assertEqual(
            WatchlistTab._format_dividend_date("2026-09-15"),
            "2026-09-15",
        )
        self.assertEqual(
            WatchlistTab._format_dividend_date(
                "2026-09-15T00:00:00"
            ),
            "2026-09-15",
        )
        self.assertEqual(
            WatchlistTab._format_dividend_date(""),
            "—",
        )
        self.assertEqual(
            WatchlistTab._format_dividend_date(None),
            "—",
        )


if __name__ == "__main__":
    unittest.main()
