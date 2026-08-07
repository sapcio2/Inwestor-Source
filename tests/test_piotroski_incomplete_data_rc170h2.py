import sqlite3
import unittest

from app.backend.piotroski import piotroski_f_score


class PiotroskiIncompleteDataRC170h2Tests(unittest.TestCase):
    def test_missing_gross_profit_and_shares_do_not_get_guessed(self):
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
                    net_income REAL,
                    operating_cash_flow REAL,
                    total_assets REAL,
                    total_debt REAL,
                    current_assets REAL,
                    current_liabilities REAL
                );
            """)
            for ident, year in ((1, 2024), (2, 2025)):
                c.execute(
                    """
                    INSERT INTO financial_statements VALUES(
                        ?, 'GPW','AAA',?,'ANNUAL',?,'PLN',
                        1000,80,100,1000,200,300,150
                    )
                    """,
                    (ident, f"{year}-12-31", year),
                )
            c.commit()

            result = piotroski_f_score(c, market="GPW", ticker="AAA")

            self.assertFalse(result["complete"])
            self.assertIsNone(result["score"])
            self.assertLess(result["available_points"], 9)
            unavailable = {
                item["code"] for item in result["criteria"]
                if not item["available"]
            }
            self.assertIn("F7_NO_DILUTION", unavailable)
            self.assertIn("F8_GROSS_MARGIN_UP", unavailable)
            f7 = next(item for item in result["criteria"] if item["code"] == "F7_NO_DILUTION")
            self.assertIn("nie jest zgadywane", f7["explanation"])
            self.assertTrue(result["warnings"])
        finally:
            c.close()


if __name__ == "__main__":
    unittest.main()
