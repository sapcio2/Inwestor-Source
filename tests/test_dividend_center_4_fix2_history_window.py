import sqlite3
import unittest

from app.services.gpw_dividend_history import backfill_years, maintenance_years, sync_gpw_dividend_history


class DividendCenter4Fix2WindowTests(unittest.TestCase):
    def test_backfill_is_ten_full_years_plus_current(self):
        self.assertEqual(backfill_years(current_year=2026), list(range(2016, 2027)))

    def test_daily_maintenance_is_previous_and_current_year(self):
        self.assertEqual(maintenance_years(current_year=2026), [2025, 2026])

    def test_default_sync_uses_maintenance_window(self):
        conn = sqlite3.connect(":memory:")
        conn.row_factory = sqlite3.Row
        conn.execute("""
            CREATE TABLE dividend_history_external (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                ticker TEXT NOT NULL,
                company_name TEXT NOT NULL DEFAULT '',
                ex_date TEXT NOT NULL,
                payment_date TEXT NOT NULL DEFAULT '',
                amount_per_share REAL NOT NULL DEFAULT 0,
                currency TEXT NOT NULL DEFAULT '',
                source TEXT NOT NULL,
                updated_at TEXT NOT NULL,
                UNIQUE(ticker,ex_date,source)
            )
        """)
        years = []
        def fetcher(year):
            years.append(year)
            return []
        result = sync_gpw_dividend_history(conn, fetcher=fetcher)
        self.assertEqual(years, maintenance_years())
        self.assertEqual(result["years"], maintenance_years())
        conn.close()


if __name__ == "__main__":
    unittest.main()
