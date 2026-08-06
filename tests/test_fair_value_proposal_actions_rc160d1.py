from __future__ import annotations
import sqlite3
import unittest
from app.backend.fair_value import create_batch, list_proposals

class FairValueProposalActionsTests(unittest.TestCase):
    def setUp(self):
        self.c=sqlite3.connect(":memory:");self.c.row_factory=sqlite3.Row
        self.c.executescript("""CREATE TABLE fundamentals(ticker TEXT, name TEXT, market TEXT, currency TEXT, pe REAL, pb REAL, ev_ebitda REAL, earnings_growth REAL, roe REAL, free_cash_flow REAL, market_cap REAL, updated_at TEXT);CREATE TABLE quotes(ticker TEXT,price REAL);CREATE TABLE watchlist(market TEXT,ticker TEXT,fair_value REAL,fair_value_source TEXT);INSERT INTO fundamentals VALUES('AAA','AAA','GPW','PLN',10,1.2,7,8,12,100,1000,'now');INSERT INTO quotes VALUES('AAA',20);INSERT INTO watchlist VALUES('GPW','AAA',NULL,'');""")
    def tearDown(self): self.c.close()
    def test_batch_missing_creates_once(self):
        first=create_batch(self.c,mode='MISSING');self.assertEqual(first['created_count'],1)
        second=create_batch(self.c,mode='MISSING');self.assertEqual(second['created_count'],0);self.assertEqual(second['skipped_count'],1)
        self.assertEqual(list_proposals(self.c)['total'],1)
    def test_batch_all_recalculates(self):
        create_batch(self.c,mode='ALL');create_batch(self.c,mode='ALL');self.assertEqual(list_proposals(self.c)['total'],2)

if __name__=='__main__': unittest.main()
