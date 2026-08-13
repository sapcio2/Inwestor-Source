import sqlite3
import unittest
from app.backend.market_intelligence import _canonical_active_fair_value

class CanonicalActiveFairValueRC1120dTests(unittest.TestCase):
    def setUp(self):
        self.c=sqlite3.connect(":memory:"); self.c.row_factory=sqlite3.Row
        self.c.executescript("""
        CREATE TABLE watchlist(ticker TEXT,market TEXT,fair_value REAL,fair_value_source TEXT);
        CREATE TABLE fair_value_proposals(id INTEGER PRIMARY KEY,market TEXT,ticker TEXT,proposed_fair_value REAL,status TEXT);
        """)
    def tearDown(self): self.c.close()

    def test_approved_outside_watchlist(self):
        self.c.execute("INSERT INTO fair_value_proposals VALUES(1,'GPW','ATG',4.79,'APPROVED')")
        self.assertEqual(_canonical_active_fair_value(self.c,"GPW","ATG"),4.79)

    def test_pending_does_not_hide_approved(self):
        self.c.executescript("""
        INSERT INTO fair_value_proposals VALUES(1,'GPW','AAA',40,'APPROVED');
        INSERT INTO fair_value_proposals VALUES(2,'GPW','AAA',55,'PENDING');
        """)
        self.assertEqual(_canonical_active_fair_value(self.c,"GPW","AAA"),40.0)

    def test_rejected_does_not_hide_approved(self):
        self.c.executescript("""
        INSERT INTO fair_value_proposals VALUES(1,'GPW','AAA',40,'APPROVED');
        INSERT INTO fair_value_proposals VALUES(2,'GPW','AAA',70,'REJECTED');
        """)
        self.assertEqual(_canonical_active_fair_value(self.c,"GPW","AAA"),40.0)

    def test_watchlist_fallback(self):
        self.c.execute("INSERT INTO watchlist VALUES('AAA','GPW',71.71,'MANUAL')")
        self.c.execute("INSERT INTO fair_value_proposals VALUES(2,'GPW','AAA',60.31,'PENDING')")
        self.assertEqual(_canonical_active_fair_value(self.c,"GPW","AAA"),71.71)

    def test_approved_priority_over_watchlist(self):
        self.c.execute("INSERT INTO watchlist VALUES('AAA','GPW',71.71,'MANUAL')")
        self.c.execute("INSERT INTO fair_value_proposals VALUES(3,'GPW','AAA',65.5,'APPROVED')")
        self.assertEqual(_canonical_active_fair_value(self.c,"GPW","AAA"),65.5)

    def test_missing_returns_none(self):
        self.assertIsNone(_canonical_active_fair_value(self.c,"GPW","NONE"))

if __name__=="__main__": unittest.main()
