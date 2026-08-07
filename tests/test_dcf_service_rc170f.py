import sqlite3
import unittest

from app.backend.dcf_valuation import DCFAssumptions, dcf_valuation


class DCFServiceRC170fTests(unittest.TestCase):
    def setUp(self):
        self.c = sqlite3.connect(":memory:")
        self.c.row_factory = sqlite3.Row
        self.c.executescript("""
            CREATE TABLE financial_statements(
                id INTEGER PRIMARY KEY,
                market TEXT, ticker TEXT, period_end TEXT, period_type TEXT,
                fiscal_year INTEGER, fiscal_quarter INTEGER, currency TEXT,
                revenue REAL, ebitda REAL, ebit REAL, net_income REAL, eps REAL,
                free_cash_flow REAL, total_debt REAL, cash_and_cash_equivalents REAL
            );
            CREATE TABLE fundamentals(
                id INTEGER PRIMARY KEY,
                market TEXT, ticker TEXT, currency TEXT, market_cap REAL,
                updated_at TEXT
            );
            CREATE TABLE quotes(ticker TEXT, price REAL);
        """)
        self.c.execute(
            "INSERT INTO financial_statements VALUES(1,'GPW','AAA','2025-12-31','ANNUAL',2025,NULL,'PLN',1000,200,150,100,2,100,200,50)"
        )
        self.c.execute(
            "INSERT INTO fundamentals VALUES(1,'GPW','AAA','PLN',1000,'2026-01-01')"
        )
        self.c.execute("INSERT INTO quotes VALUES('AAA',10)")
        self.c.commit()

    def tearDown(self):
        self.c.close()

    def test_service_derives_shares_from_market_cap_and_price(self):
        result = dcf_valuation(
            self.c,
            market="GPW",
            ticker="AAA",
            assumptions=DCFAssumptions(
                forecast_growth_pct=5,
                wacc_pct=10,
                terminal_growth_pct=2.5,
            ),
        )
        self.assertAlmostEqual(result["shares_outstanding"], 100.0)
        self.assertEqual(result["shares_source"], "market_cap/current_price")
        self.assertIsNotNone(result["intrinsic_value_per_share"])
        self.assertIsNotNone(result["upside_pct"])


if __name__ == "__main__":
    unittest.main()
