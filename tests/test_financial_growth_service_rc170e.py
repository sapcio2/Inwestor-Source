import sqlite3
import unittest

from app.backend.financial_growth import growth_history, growth_summary, universe_growth
from app.backend.financial_statements import save_financial_statement
from app.database.migrations import migrate


class FinancialGrowthServiceRC170eTests(unittest.TestCase):
    def setUp(self):
        self.c = sqlite3.connect(":memory:")
        self.c.row_factory = sqlite3.Row
        migrate(self.c)
        self.c.execute("""
            INSERT INTO market_intelligence_universe(
                market,ticker,name,currency,provider_ticker,enabled,favorite,created_at,updated_at
            ) VALUES('GPW','AAA','AAA','PLN','AAA.WA',1,0,'x','x')
        """)
        values = [
            (2020, 100, 1.00, 10, 8, 12, 15),
            (2021, 110, 1.10, 11, 9, 13, 16),
            (2022, 121, 1.21, 12, 10, 14, 17),
            (2023, 133.1, 1.331, 13, 11, 15, 18),
            (2024, 146.41, 1.4641, 14, 12, 16, 19),
            (2025, 161.051, 1.61051, 15, 13, 17, 20),
        ]
        for year, revenue, eps, net_income, fcf, ebit, ebitda in values:
            save_financial_statement(
                self.c,
                market="GPW", ticker="AAA",
                period_end=f"{year}-12-31", period_type="ANNUAL",
                fiscal_year=year, currency="PLN",
                revenue=revenue, eps=eps, net_income=net_income,
                free_cash_flow=fcf, ebit=ebit, ebitda=ebitda,
            )

    def tearDown(self):
        self.c.close()

    def test_summary_yoy_cagr_and_trend(self):
        summary = growth_summary(self.c, market="GPW", ticker="AAA")
        revenue = next(item for item in summary["metrics"] if item["metric"] == "revenue")
        self.assertAlmostEqual(revenue["yoy_pct"], 10.0, places=4)
        self.assertAlmostEqual(revenue["cagr_3y_pct"], 10.0, places=3)
        self.assertAlmostEqual(revenue["cagr_5y_pct"], 10.0, places=3)
        self.assertEqual(revenue["trend"], "UP")
        self.assertGreaterEqual(revenue["consecutive_growth_periods"], 4)

    def test_history_contains_yoy(self):
        history = growth_history(self.c, market="GPW", ticker="AAA", metric="revenue")
        self.assertEqual(history["total"], 6)
        self.assertIsNone(history["items"][0]["yoy_pct"])
        self.assertAlmostEqual(history["items"][-1]["yoy_pct"], 10.0, places=4)

    def test_universe_contains_company(self):
        report = universe_growth(self.c)
        self.assertEqual(report["total"], 1)
        self.assertEqual(report["items"][0]["ticker"], "AAA")


if __name__ == "__main__":
    unittest.main()
