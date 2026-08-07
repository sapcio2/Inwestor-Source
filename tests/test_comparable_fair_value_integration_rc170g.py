import sqlite3
import unittest

from app.backend.fair_value import create_proposal


class ComparableFairValueIntegrationRC170gTests(unittest.TestCase):
    def test_comparables_are_added_to_fair_value_when_peer_data_exist(self):
        c = sqlite3.connect(":memory:")
        c.row_factory = sqlite3.Row
        try:
            c.executescript("""
                CREATE TABLE fundamentals(
                    id INTEGER PRIMARY KEY, market TEXT, ticker TEXT, currency TEXT,
                    pe REAL, pb REAL, ev_ebitda REAL, earnings_growth REAL, roe REAL,
                    free_cash_flow REAL, market_cap REAL, updated_at TEXT
                );
                CREATE TABLE quotes(ticker TEXT, price REAL);
                CREATE TABLE watchlist(id INTEGER PRIMARY KEY, market TEXT, ticker TEXT, sector TEXT);
            """)
            c.execute("INSERT INTO fundamentals VALUES(1,'GPW','AAA','PLN',10,1,6,10,15,100,1000,'x')")
            c.execute("INSERT INTO quotes VALUES('AAA',10)")
            c.execute("INSERT INTO watchlist VALUES(1,'GPW','AAA','TECH')")
            for ident,ticker,pe,pb,ev in ((2,'BBB',12,1.2,7),(3,'CCC',14,1.4,8),(4,'DDD',16,1.6,9)):
                c.execute("INSERT INTO fundamentals VALUES(?,?,?,?,?,?,?,?,?,?,?,?)",
                          (ident,'GPW',ticker,'PLN',pe,pb,ev,10,15,100,1000,'x'))
                c.execute("INSERT INTO watchlist VALUES(?,?,?,?)",(ident,'GPW',ticker,'TECH'))
            c.commit()
            proposal = create_proposal(c, market='GPW', ticker='AAA')
            self.assertIn("COMPARABLES", {item["model"] for item in proposal["models"]})
        finally:
            c.close()


if __name__ == "__main__":
    unittest.main()
