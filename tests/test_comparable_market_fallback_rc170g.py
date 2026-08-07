import sqlite3
import unittest

from app.backend.comparable_valuation import comparable_valuation


class ComparableMarketFallbackRC170gTests(unittest.TestCase):
    def test_market_fallback_is_explicit_when_sector_sample_is_too_small(self):
        c = sqlite3.connect(":memory:")
        c.row_factory = sqlite3.Row
        try:
            c.executescript("""
                CREATE TABLE fundamentals(
                    id INTEGER PRIMARY KEY, market TEXT, ticker TEXT, currency TEXT,
                    pe REAL, pb REAL, ev_ebitda REAL, market_cap REAL, updated_at TEXT
                );
                CREATE TABLE quotes(ticker TEXT, price REAL);
                CREATE TABLE watchlist(id INTEGER PRIMARY KEY, market TEXT, ticker TEXT, sector TEXT);
            """)
            c.execute("INSERT INTO fundamentals VALUES(1,'GPW','AAA','PLN',10,1,6,1000,'x')")
            c.execute("INSERT INTO quotes VALUES('AAA',10)")
            c.execute("INSERT INTO watchlist VALUES(1,'GPW','AAA','TECH')")
            for ident,ticker,sector,pe in (
                (2,'BBB','TECH',12),
                (3,'CCC','BANK',14),
                (4,'DDD','FOOD',16),
                (5,'EEE','ENERGY',18),
            ):
                c.execute("INSERT INTO fundamentals VALUES(?,?,?,?,?,?,?,?,'x')",
                          (ident,'GPW',ticker,'PLN',pe,1.2,7,1000))
                c.execute("INSERT INTO watchlist VALUES(?,?,?,?)",(ident,'GPW',ticker,sector))
            c.commit()
            result = comparable_valuation(c, market="GPW", ticker="AAA")
            self.assertEqual(result["peer_source"], "MARKET")
            self.assertTrue(any("Za mało porównywalnych" in item for item in result["warnings"]))
        finally:
            c.close()


if __name__ == "__main__":
    unittest.main()
