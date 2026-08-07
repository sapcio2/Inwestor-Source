import sqlite3
import unittest

from app.backend.altman import altman_z_score


class AltmanZScoreRC170h3Tests(unittest.TestCase):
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
                total_assets REAL,
                total_liabilities REAL,
                current_assets REAL,
                current_liabilities REAL,
                retained_earnings REAL
            );
            CREATE TABLE fundamentals(
                id INTEGER PRIMARY KEY,
                market TEXT,
                ticker TEXT,
                market_cap REAL,
                updated_at TEXT
            );
        """)

    def tearDown(self):
        self.c.close()

    def seed(self, *, revenue, ebit, assets, liabilities,
             current_assets, current_liabilities, retained_earnings, market_cap):
        self.c.execute(
            """
            INSERT INTO financial_statements VALUES(
                1,'GPW','AAA','2025-12-31','ANNUAL',2025,'PLN',
                ?,?,?,?,?,?,?
            )
            """,
            (
                revenue, ebit, assets, liabilities,
                current_assets, current_liabilities, retained_earnings,
            ),
        )
        self.c.execute(
            "INSERT INTO fundamentals VALUES(1,'GPW','AAA',?,'2026-01-01')",
            (market_cap,),
        )
        self.c.commit()

    def test_safe_company(self):
        self.seed(
            revenue=1500,
            ebit=250,
            assets=1000,
            liabilities=300,
            current_assets=500,
            current_liabilities=150,
            retained_earnings=300,
            market_cap=1200,
        )
        result = altman_z_score(self.c, market="gpw", ticker="aaa")
        self.assertTrue(result["complete"])
        self.assertEqual(result["available_components"], 5)
        self.assertEqual(result["coverage_pct"], 100.0)
        self.assertEqual(result["zone"], "SAFE")
        self.assertEqual(result["bankruptcy_risk"], "LOW")
        self.assertGreater(result["z_score"], 2.99)

    def test_distress_company(self):
        self.seed(
            revenue=300,
            ebit=10,
            assets=1000,
            liabilities=900,
            current_assets=100,
            current_liabilities=250,
            retained_earnings=-100,
            market_cap=80,
        )
        result = altman_z_score(self.c, market="GPW", ticker="AAA")
        self.assertTrue(result["complete"])
        self.assertEqual(result["zone"], "DISTRESS")
        self.assertEqual(result["bankruptcy_risk"], "HIGH")
        self.assertLess(result["z_score"], 1.81)

    def test_grey_zone(self):
        self.seed(
            revenue=700,
            ebit=80,
            assets=1000,
            liabilities=600,
            current_assets=300,
            current_liabilities=200,
            retained_earnings=100,
            market_cap=600,
        )
        result = altman_z_score(self.c, market="GPW", ticker="AAA")
        self.assertTrue(result["complete"])
        self.assertEqual(result["zone"], "GREY")
        self.assertEqual(result["bankruptcy_risk"], "MEDIUM")

    def test_components_are_explainable(self):
        self.seed(
            revenue=1500,
            ebit=250,
            assets=1000,
            liabilities=300,
            current_assets=500,
            current_liabilities=150,
            retained_earnings=300,
            market_cap=1200,
        )
        result = altman_z_score(self.c, market="GPW", ticker="AAA")
        self.assertEqual(len(result["components"]), 5)
        coefficients = [1.2, 1.4, 3.3, 0.6, 1.0]
        self.assertEqual(
            [item["coefficient"] for item in result["components"]],
            coefficients,
        )
        for item in result["components"]:
            self.assertTrue(item["code"])
            self.assertTrue(item["explanation"])
            self.assertIsNotNone(item["contribution"])


if __name__ == "__main__":
    unittest.main()
