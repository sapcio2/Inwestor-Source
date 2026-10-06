import sqlite3
import unittest

from app.backend.financial_health import model_readiness
from app.backend.piotroski import piotroski_f_score
from app.backend.share_count import shares_pair

class FinancialHealthRC409Fix4Tests(unittest.TestCase):
    def _base_statement(self, **extra):
        row = {
            "net_income": 80, "operating_cash_flow": 100,
            "total_assets": 1000, "total_debt": 200,
            "current_assets": 300, "current_liabilities": 150,
            "revenue": 1000, "gross_profit": 400,
        }
        row.update(extra)
        return row

    def test_statement_aliases_are_accepted(self):
        c = sqlite3.connect(":memory:")
        try:
            current = self._base_statement(weighted_average_shares_diluted=100)
            previous = self._base_statement(weighted_average_shares=100)
            self.assertEqual(
                shares_pair(c, market="GPW", ticker="AAA", current=current, previous=previous),
                (100.0, 100.0, "FINANCIAL_STATEMENTS"),
            )
            r = model_readiness(c, market="GPW", ticker="AAA", current=current, previous=previous)["PIOTROSKI"]
            self.assertTrue(r["ready"])
            self.assertEqual(r["coverage_pct"], 100.0)
        finally:
            c.close()

    def test_missing_current_share_is_reported_canonically(self):
        c = sqlite3.connect(":memory:")
        try:
            current = self._base_statement()
            previous = self._base_statement(weighted_average_shares_diluted=100)
            r = model_readiness(c, market="GPW", ticker="AAA", current=current, previous=previous)["PIOTROSKI"]
            self.assertFalse(r["ready"])
            self.assertIn("shares_outstanding", r["missing_current"])
            self.assertNotIn("shares_outstanding", r["missing_previous"])
        finally:
            c.close()

    def test_missing_previous_share_is_reported_canonically(self):
        c = sqlite3.connect(":memory:")
        try:
            current = self._base_statement(shares_outstanding=100)
            previous = self._base_statement()
            r = model_readiness(c, market="GPW", ticker="AAA", current=current, previous=previous)["PIOTROSKI"]
            self.assertFalse(r["ready"])
            self.assertNotIn("shares_outstanding", r["missing_current"])
            self.assertIn("shares_outstanding", r["missing_previous"])
        finally:
            c.close()

    def test_fundamentals_history_satisfies_readiness(self):
        c = sqlite3.connect(":memory:")
        try:
            c.execute("CREATE TABLE fundamentals(market TEXT,ticker TEXT,shares_outstanding REAL,updated_at TEXT)")
            c.executemany(
                "INSERT INTO fundamentals VALUES('GPW','AAA',?,?)",
                [(100, "2026-01-02"), (105, "2025-01-02")],
            )
            r = model_readiness(
                c, market="GPW", ticker="AAA",
                current=self._base_statement(), previous=self._base_statement()
            )["PIOTROSKI"]
            self.assertTrue(r["ready"])
            self.assertEqual(r["coverage_pct"], 100.0)
        finally:
            c.close()

    def test_piotroski_f7_uses_diluted_average_shares(self):
        c = sqlite3.connect(":memory:")
        c.row_factory = sqlite3.Row
        try:
            c.executescript("""
                CREATE TABLE financial_statements(
                    id INTEGER PRIMARY KEY, market TEXT, ticker TEXT,
                    period_end TEXT, period_type TEXT, fiscal_year INTEGER,
                    currency TEXT, revenue REAL, gross_profit REAL,
                    net_income REAL, operating_cash_flow REAL,
                    total_assets REAL, total_debt REAL, current_assets REAL,
                    current_liabilities REAL,
                    weighted_average_shares_diluted REAL
                );
            """)
            rows = [
                (1,"2024-12-31",2024,900,270,50,60,1000,300,200,150,105),
                (2,"2025-12-31",2025,1100,385,90,120,1050,250,260,150,100),
            ]
            c.executemany("""
                INSERT INTO financial_statements VALUES(
                    ?, 'GPW','AAA',?,'ANNUAL',?,'PLN',?,?,?,?,?,?,?,?,?
                )
            """, rows)
            result = piotroski_f_score(c, market="GPW", ticker="AAA")
            f7 = next(x for x in result["criteria"] if x["code"] == "F7_NO_DILUTION")
            self.assertTrue(f7["available"])
            self.assertTrue(f7["passed"])
            self.assertIn("FINANCIAL_STATEMENTS", f7["explanation"])
        finally:
            c.close()

if __name__ == "__main__":
    unittest.main()
