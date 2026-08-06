import sqlite3, unittest
from app.database.db import init_schema
from app.backend.market_intelligence import intelligence_status, list_fundamentals, refresh_one
class FakeProvider:
 name="TEST"
 def fetch(self,symbol): return {"pe":10.0,"pb":2.0,"ev_ebitda":7.0,"roe":15.0,"net_margin":8.0,"revenue_growth":5.0,"earnings_growth":6.0,"debt_to_equity":20.0,"free_cash_flow":100.0,"total_revenue":1000.0,"net_income":100.0,"fundamental_score":75,"fundamental_rating":"MOCNE","source":"TEST"}
class MarketIntelligenceServiceTests(unittest.TestCase):
 def setUp(self):
  self.c=sqlite3.connect(":memory:");self.c.row_factory=sqlite3.Row;init_schema(self.c);self.c.execute("INSERT INTO instruments(ticker,ticker_full,name,market,currency) VALUES('AAA','AAA.WA','Alpha','GPW','PLN')");self.c.commit()
 def tearDown(self): self.c.close()
 def test_refresh_and_status(self):
  result=refresh_one(self.c,market="GPW",ticker="AAA",provider=FakeProvider());self.assertEqual(result["updated"],1);self.assertEqual(list_fundamentals(self.c)["total"],1);self.assertEqual(intelligence_status(self.c)["cached_count"],1)
