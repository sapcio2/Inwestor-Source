import sqlite3
import unittest

from app.backend.fair_value import create_proposal


class ComparableOptionalCompatibilityRC170gTests(unittest.TestCase):
    def test_fair_value_works_with_single_company_and_no_peer_sample(self):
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
            """)
            c.execute("INSERT INTO fundamentals VALUES(1,'GPW','AAA','PLN',10,1,6,10,15,100,1000,'x')")
            c.execute("INSERT INTO quotes VALUES('AAA',10)")
            c.commit()
            proposal = create_proposal(c, market='GPW', ticker='AAA')
            self.assertTrue(proposal["models"])
            self.assertNotIn("COMPARABLES", {item["model"] for item in proposal["models"]})
            self.assertTrue(any("Comparables: pominięto" in item for item in proposal["warnings"]))
        finally:
            c.close()


if __name__ == "__main__":
    unittest.main()
