import sqlite3
import unittest

from app.backend.comparable_valuation import comparable_valuation


class ComparableValuationEngineRC170gTests(unittest.TestCase):
    def setUp(self):
        self.c = sqlite3.connect(":memory:")
        self.c.row_factory = sqlite3.Row
        self.c.executescript("""
            CREATE TABLE fundamentals(
                id INTEGER PRIMARY KEY,
                market TEXT, ticker TEXT, currency TEXT,
                pe REAL, pb REAL, ev_ebitda REAL,
                market_cap REAL, updated_at TEXT
            );
            CREATE TABLE financial_statements(
                id INTEGER PRIMARY KEY,
                market TEXT, ticker TEXT, period_end TEXT, period_type TEXT,
                currency TEXT, revenue REAL, ebitda REAL, eps REAL,
                total_debt REAL, cash_and_cash_equivalents REAL
            );
            CREATE TABLE quotes(ticker TEXT, price REAL);
            CREATE TABLE watchlist(
                id INTEGER PRIMARY KEY, market TEXT, ticker TEXT, sector TEXT
            );
        """)
        # Target
        self.c.execute("INSERT INTO fundamentals VALUES(1,'GPW','AAA','PLN',10,1.0,6,1000,'2026-01-01')")
        self.c.execute("INSERT INTO financial_statements VALUES(1,'GPW','AAA','2025-12-31','ANNUAL','PLN',500,100,1.0,100,20)")
        self.c.execute("INSERT INTO quotes VALUES('AAA',10)")
        self.c.execute("INSERT INTO watchlist VALUES(1,'GPW','AAA','TECH')")
        # Three sector peers.
        peers = [
            (2,'BBB',12,1.2,7,1200,600,120),
            (3,'CCC',14,1.4,8,1400,700,140),
            (4,'DDD',16,1.6,9,1600,800,160),
        ]
        for ident,ticker,pe,pb,ev,cap,revenue,ebitda in peers:
            self.c.execute(
                "INSERT INTO fundamentals VALUES(?,?,?,?,?,?,?,?,'2026-01-01')",
                (ident,'GPW',ticker,'PLN',pe,pb,ev,cap),
            )
            self.c.execute(
                "INSERT INTO financial_statements VALUES(?,?,?,?,?,?,?,?,?,?,?)",
                (ident,'GPW',ticker,'2025-12-31','ANNUAL','PLN',revenue,ebitda,1.0,0,0),
            )
            self.c.execute("INSERT INTO watchlist VALUES(?,?,?,?)", (ident,'GPW',ticker,'TECH'))
        self.c.commit()

    def tearDown(self):
        self.c.close()

    def test_sector_medians_produce_bear_base_bull(self):
        result = comparable_valuation(self.c, market="GPW", ticker="AAA")
        self.assertEqual(result["peer_source"], "SECTOR")
        self.assertEqual(result["peer_universe_count"], 3)
        self.assertGreaterEqual(len(result["models"]), 3)
        self.assertLess(result["bear_value"], result["base_value"])
        self.assertLess(result["base_value"], result["bull_value"])
        self.assertGreater(result["confidence_score"], 0)
        pe = next(item for item in result["models"] if item["model"] == "PE")
        self.assertAlmostEqual(pe["target_median"], 14.0)
        self.assertAlmostEqual(pe["base_value"], 14.0)

    def test_ps_is_derived_from_market_cap_and_revenue(self):
        result = comparable_valuation(self.c, market="GPW", ticker="AAA")
        ps = next(item for item in result["models"] if item["model"] == "PS")
        self.assertAlmostEqual(ps["target_median"], 2.0)


if __name__ == "__main__":
    unittest.main()
