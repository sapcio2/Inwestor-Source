import sqlite3
import unittest
from app.backend.market_intelligence import _canonical_active_fair_value

class CanonicalActiveFairValueATGRegressionRC1120dTests(unittest.TestCase):
    def test_atg_approved_without_watchlist_row(self):
        c=sqlite3.connect(":memory:"); c.row_factory=sqlite3.Row
        try:
            c.executescript("""
            CREATE TABLE watchlist(ticker TEXT,market TEXT,fair_value REAL,fair_value_source TEXT);
            CREATE TABLE fair_value_proposals(id INTEGER PRIMARY KEY,market TEXT,ticker TEXT,proposed_fair_value REAL,status TEXT);
            INSERT INTO fair_value_proposals VALUES(2935,'GPW','ATG',4.79,'APPROVED');
            """)
            self.assertEqual(_canonical_active_fair_value(c,"GPW","ATG"),4.79)
            self.assertEqual(c.execute("SELECT COUNT(*) FROM watchlist WHERE ticker='ATG'").fetchone()[0],0)
        finally:
            c.close()

if __name__=="__main__": unittest.main()
