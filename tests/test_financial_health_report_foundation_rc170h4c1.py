import sqlite3
import unittest
from app.backend.financial_health_report import financial_health_report


class FinancialHealthReportFoundationRC170h4c1Tests(unittest.TestCase):
    def setUp(self):
        self.c=sqlite3.connect(":memory:"); self.c.row_factory=sqlite3.Row
        self.c.executescript("""
        CREATE TABLE financial_statements(
            id INTEGER PRIMARY KEY, market TEXT, ticker TEXT, period_end TEXT,
            period_type TEXT, fiscal_year INTEGER, currency TEXT, revenue REAL,
            ebit REAL, net_income REAL, operating_cash_flow REAL, total_assets REAL,
            total_liabilities REAL, current_assets REAL, current_liabilities REAL,
            total_debt REAL, retained_earnings REAL, shares_outstanding REAL,
            accounts_receivable REAL, gross_profit REAL, property_plant_equipment REAL,
            depreciation REAL, sga_expense REAL, income_from_continuing_operations REAL
        );
        CREATE TABLE fundamentals(
            id INTEGER PRIMARY KEY, market TEXT, ticker TEXT, market_cap REAL,
            shares_outstanding REAL, updated_at TEXT
        );
        """)
    def tearDown(self): self.c.close()

    def add(self, ident, year, vals):
        row=(ident,"GPW","AAA",f"{year}-12-31","ANNUAL",year,"PLN")+tuple(vals)
        self.c.execute("INSERT INTO financial_statements VALUES("+",".join(["?"]*24)+")",row)

    def seed(self):
        self.add(1,2024,(1000,100,60,75,1000,400,300,180,220,180,100,100,380,400,40,120,60))
        self.add(2,2025,(1200,150,90,120,1050,390,350,170,190,240,100,110,480,410,38,125,90))
        self.c.execute("INSERT INTO fundamentals VALUES(1,'GPW','AAA',1500,100,'2026-01-01')")
        self.c.commit()

    def test_report_aggregates_three_models(self):
        self.seed()
        r=financial_health_report(self.c,market="gpw",ticker="aaa")
        self.assertEqual(r["report_version"],"FINANCIAL_HEALTH_REPORT_V1")
        self.assertEqual(list(r["models"]),["PIOTROSKI","ALTMAN","BENEISH"])
        self.assertEqual(r["current_period_end"],"2025-12-31")
        self.assertEqual(r["previous_period_end"],"2024-12-31")
        self.assertEqual(r["total_models"],3)

    def test_complete_data_produces_complete_report(self):
        self.seed()
        r=financial_health_report(self.c,market="GPW",ticker="AAA")
        self.assertTrue(r["complete"])
        self.assertEqual(r["status"],"COMPLETE")
        self.assertEqual(r["complete_models"],3)
        self.assertEqual(r["aggregate_coverage_pct"],100.0)

    def test_no_composite_score_yet(self):
        self.seed()
        r=financial_health_report(self.c,market="GPW",ticker="AAA")
        self.assertNotIn("score",r)
        self.assertNotIn("health_score",r)
        self.assertNotIn("rating",r)


if __name__=="__main__":
    unittest.main()
