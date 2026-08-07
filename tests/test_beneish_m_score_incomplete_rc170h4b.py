import sqlite3
import unittest
from app.backend.beneish import beneish_m_score


class BeneishMScoreIncompleteRC170h4bTests(unittest.TestCase):
    def test_missing_fields_do_not_create_partial_final_score(self):
        c = sqlite3.connect(":memory:")
        c.row_factory = sqlite3.Row
        try:
            c.executescript("""
                CREATE TABLE financial_statements(
                    id INTEGER PRIMARY KEY,
                    market TEXT, ticker TEXT, period_end TEXT, period_type TEXT,
                    fiscal_year INTEGER, currency TEXT, revenue REAL,
                    total_assets REAL, total_liabilities REAL,
                    operating_cash_flow REAL
                );
            """)
            c.execute("INSERT INTO financial_statements VALUES(1,'GPW','AAA','2024-12-31','ANNUAL',2024,'PLN',1000,1000,400,80)")
            c.execute("INSERT INTO financial_statements VALUES(2,'GPW','AAA','2025-12-31','ANNUAL',2025,'PLN',1100,1000,400,90)")
            c.commit()
            result = beneish_m_score(c, market="GPW", ticker="AAA")
            self.assertFalse(result["complete"])
            self.assertIsNone(result["m_score"])
            self.assertEqual(result["risk"], "INCOMPLETE")
            self.assertLess(result["available_components"], 8)
            self.assertTrue(any("nie jest kompletny" in w for w in result["warnings"]))
        finally:
            c.close()


if __name__ == "__main__":
    unittest.main()
