import sqlite3, unittest
from app.backend.fair_value import create_proposal, list_proposals, review_proposal
class FairValueEngineTests(unittest.TestCase):
 def setUp(self):
  self.c=sqlite3.connect(':memory:');self.c.row_factory=sqlite3.Row
  self.c.executescript("""CREATE TABLE fundamentals(ticker TEXT,name TEXT,market TEXT,currency TEXT,updated_at TEXT,pe REAL,pb REAL,ev_ebitda REAL,roe REAL,earnings_growth REAL,free_cash_flow REAL,market_cap REAL);CREATE TABLE quotes(ticker TEXT PRIMARY KEY,price REAL);CREATE TABLE watchlist(ticker TEXT,market TEXT,fair_value REAL,fair_value_source TEXT);INSERT INTO fundamentals VALUES('AAA','AAA','GPW','PLN','2026-08-06',10,1.2,7,18,12,100,1000);INSERT INTO quotes VALUES('AAA',20);INSERT INTO watchlist VALUES('AAA','GPW',NULL,'');""")
 def tearDown(self):self.c.close()
 def test_proposal_and_manual_approval(self):
  p=create_proposal(self.c,market='GPW',ticker='AAA');self.assertEqual(p['status'],'PENDING');self.assertGreater(p['proposed_fair_value'],0);self.assertGreaterEqual(len(p['models']),3)
  approved=review_proposal(self.c,p['id'],action='APPROVE');self.assertEqual(approved['status'],'APPROVED');self.assertGreater(self.c.execute("SELECT fair_value FROM watchlist").fetchone()[0],0)
  self.assertEqual(list_proposals(self.c)['total'],1)
if __name__=='__main__':unittest.main()
