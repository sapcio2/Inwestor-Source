import sqlite3
import unittest

from app.backend.altman import altman_z_score


class AltmanIncompleteDataRC170h3Tests(unittest.TestCase):
    def test_missing_retained_earnings_is_not_guessed(self):
        c = sqlite3.connect(":memory:")
        c.row_factory = sqlite3.Row
        try:
            c.executescript("""
                CREATE TABLE financial_statements(
                    id INTEGER PRIMARY KEY,
                    market TEXT,
                    ticker TEXT,
                    period_end TEXT,
                    period_type TEXT,
                    fiscal_year INTEGER,
                    currency TEXT,
                    revenue REAL,
                    ebit REAL,
                    total_assets REAL,
                    total_liabilities REAL,
                    current_assets REAL,
                    current_liabilities REAL
                );
                CREATE TABLE fundamentals(
                    id INTEGER PRIMARY KEY,
                    market TEXT,
                    ticker TEXT,
                    market_cap REAL,
                    updated_at TEXT
                );
            """)
            c.execute(
                """
                INSERT INTO financial_statements VALUES(
                    1,'GPW','AAA','2025-12-31','ANNUAL',2025,'PLN',
                    1000,100,1000,500,300,150
                )
                """
            )
            c.execute(
                "INSERT INTO fundamentals VALUES(1,'GPW','AAA',1000,'2026-01-01')"
            )
            c.commit()

            result = altman_z_score(c, market="GPW", ticker="AAA")

            self.assertFalse(result["complete"])
            self.assertIsNone(result["z_score"])
            self.assertEqual(result["zone"], "INCOMPLETE")
            self.assertEqual(result["bankruptcy_risk"], "UNKNOWN")
            x2 = next(
                item for item in result["components"]
                if item["code"] == "X2_RETAINED_EARNINGS_TO_ASSETS"
            )
            self.assertFalse(x2["available"])
            self.assertIsNone(x2["ratio"])
            self.assertTrue(result["warnings"])
        finally:
            c.close()

    def test_missing_market_cap_is_not_guessed(self):
        c = sqlite3.connect(":memory:")
        c.row_factory = sqlite3.Row
        try:
            c.executescript("""
                CREATE TABLE financial_statements(
                    id INTEGER PRIMARY KEY,
                    market TEXT,
                    ticker TEXT,
                    period_end TEXT,
                    period_type TEXT,
                    fiscal_year INTEGER,
                    currency TEXT,
                    revenue REAL,
                    ebit REAL,
                    total_assets REAL,
                    total_liabilities REAL,
                    current_assets REAL,
                    current_liabilities REAL,
                    retained_earnings REAL
                );
            """)
            c.execute(
                """
                INSERT INTO financial_statements VALUES(
                    1,'GPW','AAA','2025-12-31','ANNUAL',2025,'PLN',
                    1000,100,1000,500,300,150,200
                )
                """
            )
            c.commit()

            result = altman_z_score(c, market="GPW", ticker="AAA")
            x4 = next(
                item for item in result["components"]
                if item["code"] == "X4_MARKET_CAP_TO_LIABILITIES"
            )
            self.assertFalse(result["complete"])
            self.assertFalse(x4["available"])
            self.assertIsNone(result["z_score"])
        finally:
            c.close()


if __name__ == "__main__":
    unittest.main()
