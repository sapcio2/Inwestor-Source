import sqlite3
import unittest

from app.backend.financial_health_explainability import financial_health_explainability


class FinancialHealthExplainabilityRealReportRC170h4c3Tests(unittest.TestCase):
    def setUp(self):
        self.c = sqlite3.connect(":memory:")
        self.c.row_factory = sqlite3.Row
        self.c.executescript("""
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
                net_income REAL,
                operating_cash_flow REAL,
                total_assets REAL,
                total_liabilities REAL,
                current_assets REAL,
                current_liabilities REAL,
                total_debt REAL,
                retained_earnings REAL,
                shares_outstanding REAL,
                accounts_receivable REAL,
                gross_profit REAL,
                property_plant_equipment REAL,
                depreciation REAL,
                sga_expense REAL,
                income_from_continuing_operations REAL
            );
            CREATE TABLE fundamentals(
                id INTEGER PRIMARY KEY,
                market TEXT,
                ticker TEXT,
                market_cap REAL,
                shares_outstanding REAL,
                updated_at TEXT
            );
        """)

    def tearDown(self):
        self.c.close()

    def seed(self):
        rows = [
            (
                1,"GPW","AAA","2024-12-31","ANNUAL",2024,"PLN",
                1000,100,60,75,1000,400,300,180,220,180,100,
                100,380,400,40,120,60,
            ),
            (
                2,"GPW","AAA","2025-12-31","ANNUAL",2025,"PLN",
                1200,150,90,120,1050,390,350,170,190,240,100,
                110,480,410,38,125,90,
            ),
        ]
        for row in rows:
            self.c.execute(
                "INSERT INTO financial_statements VALUES(" + ",".join(["?"] * 24) + ")",
                row,
            )
        self.c.execute(
            "INSERT INTO fundamentals VALUES(1,'GPW','AAA',1500,100,'2026-01-01')"
        )
        self.c.commit()

    def test_real_report_has_explainability_contract(self):
        self.seed()
        result = financial_health_explainability(
            self.c,
            market="gpw",
            ticker="aaa",
        )

        self.assertIsInstance(result["score"], float)
        self.assertIn(
            result["rating"],
            {"EXCELLENT", "GOOD", "WATCH", "RISK", "DISTRESS"},
        )
        self.assertEqual(len(result["drivers"]), 3)
        self.assertIsInstance(result["risk_flags"], list)
        self.assertTrue(result["summary"])
        self.assertEqual(result["market"], "GPW")
        self.assertEqual(result["ticker"], "AAA")


if __name__ == "__main__":
    unittest.main()
