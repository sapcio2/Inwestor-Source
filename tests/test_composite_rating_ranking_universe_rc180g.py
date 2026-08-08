import sqlite3,unittest
from app.backend.composite_rating_universe import load_composite_rating_targets
class T(unittest.TestCase):
 def test_load(self):
  c=sqlite3.connect(":memory:"); c.execute("CREATE TABLE market_intelligence_universe(id INTEGER PRIMARY KEY,market TEXT,ticker TEXT,name TEXT,enabled INTEGER)"); c.executemany("INSERT INTO market_intelligence_universe(market,ticker,name,enabled) VALUES(?,?,?,?)",[("GPW","PZU","PZU",1),("USA","AAPL","Apple",1),("GPW","OFF","Off",0)])
  self.assertEqual(load_composite_rating_targets(c,market="GPW"),[{"market":"GPW","ticker":"PZU","name":"PZU"}])
