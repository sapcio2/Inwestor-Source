import sqlite3
import unittest
from unittest.mock import patch
from app.backend.financial_health_report import financial_health_report


class FinancialHealthReportIsolationRC170h4c1Tests(unittest.TestCase):
    def test_one_model_failure_is_isolated(self):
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
            INSERT INTO financial_statements VALUES(2,'GPW','AAA','2025-12-31','ANNUAL',2025,'PLN',1000,50,60,1000,400,300,150,200);
            """)
            with patch("app.backend.financial_health_report.altman_z_score",side_effect=RuntimeError("altman test failure")):
                r=financial_health_report(c,market="GPW",ticker="AAA")
            self.assertEqual(r["status"],"DEGRADED")
            self.assertEqual(r["error_models"],1)
            self.assertEqual(r["models"]["ALTMAN"]["status"],"ERROR")
            self.assertIsInstance(r["models"]["PIOTROSKI"]["result"],dict)
            self.assertIsInstance(r["models"]["BENEISH"]["result"],dict)
        finally: c.close()


if __name__=="__main__":
    unittest.main()
