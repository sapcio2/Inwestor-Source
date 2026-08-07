import sqlite3
import unittest

from app.backend.beneish import beneish_m_score


class BeneishMScoreRC170h4bTests(unittest.TestCase):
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

    def add(self, ident, year, revenue, receivables, gross_profit,
            current_assets, ppe, total_assets, depreciation, sga,
            liabilities, continuing_income, cfo):
        values = (
            ident, "GPW", "AAA", f"{year}-12-31", "ANNUAL", year, "PLN",
            revenue, receivables, gross_profit, current_assets, ppe,
            total_assets, depreciation, sga, liabilities,
            continuing_income, cfo,
        )
        self.c.execute(
            "INSERT INTO financial_statements VALUES(" + ",".join(["?"] * 18) + ")",
            values,
        )
        self.c.commit()

    def seed(self):
        self.add(1, 2024, 1000, 100, 400, 300, 400, 1000, 40, 120, 400, 90, 80)
        self.add(2, 2025, 1200, 144, 420, 320, 430, 1100, 38, 156, 500, 100, 85)

    def test_score_matches_classic_formula(self):
        self.seed()
        result = beneish_m_score(self.c, market="gpw", ticker="aaa")
        values = {item["code"]: item["value"] for item in result["breakdown"]}
        expected = (
            -4.84
            + 0.920 * values["DSRI"]
            + 0.528 * values["GMI"]
            + 0.404 * values["AQI"]
            + 0.892 * values["SGI"]
            + 0.115 * values["DEPI"]
            - 0.172 * values["SGAI"]
            + 4.679 * values["TATA"]
            - 0.327 * values["LVGI"]
        )
        self.assertTrue(result["complete"])
        self.assertEqual(result["available_components"], 8)
        self.assertEqual(result["coverage_pct"], 100.0)
        self.assertAlmostEqual(result["m_score"], expected, places=9)
        self.assertEqual(result["model_variant"], "BENEISH_8_VARIABLE")
        self.assertEqual(result["threshold"], -1.78)

    def test_breakdown_has_coefficients_and_contributions(self):
        self.seed()
        result = beneish_m_score(self.c, market="GPW", ticker="AAA")
        expected = {
            "DSRI": 0.920, "GMI": 0.528, "AQI": 0.404, "SGI": 0.892,
            "DEPI": 0.115, "SGAI": -0.172, "LVGI": -0.327, "TATA": 4.679,
        }
        self.assertEqual(len(result["breakdown"]), 8)
        for item in result["breakdown"]:
            self.assertEqual(item["coefficient"], expected[item["code"]])
            self.assertAlmostEqual(
                item["contribution"],
                item["value"] * item["coefficient"],
                places=9,
            )
            self.assertTrue(item["explanation"])


if __name__ == "__main__":
    unittest.main()
