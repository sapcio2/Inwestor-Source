import sqlite3
import unittest
from app.backend.financial_health_report import financial_health_report


class FinancialHealthReportPartialRC170h4c1Tests(unittest.TestCase):
    def test_partial_report_keeps_models(self):
        c=sqlite3.connect(":memory:"); c.row_factory=sqlite3.Row
        try:
            c.executescript("""
            CREATE TABLE financial_statements(
                id INTEGER PRIMARY KEY, market TEXT, ticker TEXT, period_end TEXT,
                period_type TEXT, fiscal_year INTEGER, currency TEXT, revenue REAL,
                net_income REAL, operating_cash_flow REAL, total_assets REAL,
                total_liabilities REAL, current_assets REAL, current_liabilities REAL,
                total_debt REAL
            );
            INSERT INTO financial_statements VALUES(1,'GPW','AAA','2024-12-31','ANNUAL',2024,'PLN',1000,50,60,1000,400,300,150,200);
            INSERT INTO financial_statements VALUES(2,'GPW','AAA','2025-12-31','ANNUAL',2025,'PLN',1100,70,90,1000,400,320,150,180);
            """)
            r=financial_health_report(c,market="GPW",ticker="AAA")
            self.assertFalse(r["complete"])
            self.assertIn(r["status"],{"PARTIAL","DEGRADED"})
            self.assertEqual(set(r["models"]),{"PIOTROSKI","ALTMAN","BENEISH"})
            self.assertLess(r["aggregate_coverage_pct"],100.0)
        finally: c.close()

    def test_missing_table_is_clear_error(self):
        c=sqlite3.connect(":memory:")
        try:
            with self.assertRaisesRegex(ValueError,"financial_statements"):
                financial_health_report(c,market="GPW",ticker="AAA")
        finally: c.close()


if __name__=="__main__":
    unittest.main()
