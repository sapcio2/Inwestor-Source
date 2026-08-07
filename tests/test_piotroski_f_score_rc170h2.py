import sqlite3
import unittest

from app.backend.piotroski import piotroski_f_score


class PiotroskiFScoreRC170h2Tests(unittest.TestCase):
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
                gross_profit REAL,
                net_income REAL,
                operating_cash_flow REAL,
                total_assets REAL,
                total_debt REAL,
                current_assets REAL,
                current_liabilities REAL,
                shares_outstanding REAL
            );
        """)

    def tearDown(self):
        self.c.close()

    def add(self, ident, year, *, revenue, gross_profit, net_income, cfo,
            assets, debt, current_assets, current_liabilities, shares):
        self.c.execute(
            """
            INSERT INTO financial_statements VALUES(
                ?, 'GPW', 'AAA', ?, 'ANNUAL', ?, 'PLN',
                ?, ?, ?, ?, ?, ?, ?, ?, ?
            )
            """,
            (
                ident, f"{year}-12-31", year,
                revenue, gross_profit, net_income, cfo,
                assets, debt, current_assets, current_liabilities, shares,
            ),
        )
        self.c.commit()

    def test_perfect_company_scores_nine(self):
        self.add(
            1, 2024,
            revenue=900, gross_profit=270, net_income=50, cfo=60,
            assets=1000, debt=300, current_assets=200,
            current_liabilities=150, shares=100,
        )
        self.add(
            2, 2025,
            revenue=1100, gross_profit=385, net_income=90, cfo=120,
            assets=1050, debt=250, current_assets=260,
            current_liabilities=150, shares=100,
        )

        result = piotroski_f_score(self.c, market="gpw", ticker="aaa")

        self.assertTrue(result["complete"])
        self.assertEqual(result["score"], 9)
        self.assertEqual(result["partial_score"], 9)
        self.assertEqual(result["available_points"], 9)
        self.assertEqual(result["coverage_pct"], 100.0)
        self.assertEqual(result["rating"], "STRONG")
        self.assertTrue(all(item["passed"] for item in result["criteria"]))

    def test_weak_company_can_score_zero(self):
        self.add(
            1, 2024,
            revenue=1000, gross_profit=400, net_income=80, cfo=100,
            assets=1000, debt=200, current_assets=300,
            current_liabilities=100, shares=100,
        )
        self.add(
            2, 2025,
            revenue=800, gross_profit=200, net_income=-20, cfo=-30,
            assets=1000, debt=400, current_assets=150,
            current_liabilities=150, shares=120,
        )

        result = piotroski_f_score(self.c, market="GPW", ticker="AAA")

        self.assertTrue(result["complete"])
        self.assertEqual(result["score"], 0)
        self.assertEqual(result["rating"], "WEAK")
        self.assertTrue(all(item["passed"] is False for item in result["criteria"]))

    def test_each_criterion_has_explanation(self):
        self.add(
            1, 2024,
            revenue=900, gross_profit=270, net_income=50, cfo=60,
            assets=1000, debt=300, current_assets=200,
            current_liabilities=150, shares=100,
        )
        self.add(
            2, 2025,
            revenue=1100, gross_profit=385, net_income=90, cfo=120,
            assets=1050, debt=250, current_assets=260,
            current_liabilities=150, shares=100,
        )
        result = piotroski_f_score(self.c, market="GPW", ticker="AAA")
        self.assertEqual(len(result["criteria"]), 9)
        for item in result["criteria"]:
            self.assertTrue(item["code"])
            self.assertTrue(item["label"])
            self.assertTrue(item["explanation"])
            self.assertIsInstance(item["required_fields"], list)


if __name__ == "__main__":
    unittest.main()
