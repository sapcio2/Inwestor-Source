import sqlite3
import unittest

from app.backend.beneish_foundation import beneish_components


class BeneishFoundationRC170h4aTests(unittest.TestCase):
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
                accounts_receivable REAL,
                gross_profit REAL,
                current_assets REAL,
                property_plant_equipment REAL,
                total_assets REAL,
                depreciation REAL,
                sga_expense REAL,
                total_liabilities REAL,
                income_from_continuing_operations REAL,
                operating_cash_flow REAL
            );
        """)

    def tearDown(self):
        self.c.close()

    def add(
        self, ident, year, *, revenue, receivables, gross_profit,
        current_assets, ppe, total_assets, depreciation, sga,
        liabilities, continuing_income, cfo,
    ):
        self.c.execute(
            """
            INSERT INTO financial_statements(
                id, market, ticker, period_end, period_type, fiscal_year, currency,
                revenue, accounts_receivable, gross_profit, current_assets,
                property_plant_equipment, total_assets, depreciation, sga_expense,
                total_liabilities, income_from_continuing_operations,
                operating_cash_flow
            ) VALUES(
                ?, 'GPW', 'AAA', ?, 'ANNUAL', ?, 'PLN',
                ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?
            )
            """,
            (
                ident, f"{year}-12-31", year,
                revenue, receivables, gross_profit, current_assets, ppe,
                total_assets, depreciation, sga, liabilities,
                continuing_income, cfo,
            ),
        )
        self.c.commit()

    def seed_complete(self):
        self.add(
            1, 2024,
            revenue=1000, receivables=100, gross_profit=400,
            current_assets=300, ppe=400, total_assets=1000,
            depreciation=40, sga=120, liabilities=400,
            continuing_income=90, cfo=80,
        )
        self.add(
            2, 2025,
            revenue=1200, receivables=144, gross_profit=420,
            current_assets=320, ppe=430, total_assets=1100,
            depreciation=38, sga=156, liabilities=500,
            continuing_income=100, cfo=85,
        )

    def test_all_eight_components_are_calculated(self):
        self.seed_complete()
        result = beneish_components(self.c, market="gpw", ticker="aaa")

        self.assertTrue(result["complete"])
        self.assertEqual(result["available_components"], 8)
        self.assertEqual(result["coverage_pct"], 100.0)
        self.assertEqual(len(result["components"]), 8)

        values = {item["code"]: item["value"] for item in result["components"]}
        self.assertAlmostEqual(values["DSRI"], 1.2, places=6)
        self.assertAlmostEqual(values["GMI"], 0.4 / 0.35, places=6)
        self.assertAlmostEqual(values["SGI"], 1.2, places=6)
        self.assertAlmostEqual(values["LVGI"], (500/1100)/(400/1000), places=6)
        self.assertAlmostEqual(values["TATA"], (100-85)/1100, places=6)

    def test_component_codes_are_exact(self):
        self.seed_complete()
        result = beneish_components(self.c, market="GPW", ticker="AAA")
        self.assertEqual(
            [item["code"] for item in result["components"]],
            ["DSRI", "GMI", "AQI", "SGI", "DEPI", "SGAI", "LVGI", "TATA"],
        )


if __name__ == "__main__":
    unittest.main()
