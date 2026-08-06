import sqlite3
import unittest
from app.database.db import init_schema
from app.backend.market_intelligence import add_universe_item, list_universe, update_universe_item, delete_universe_item, import_universe

class MarketIntelligenceUniverseRC160fTests(unittest.TestCase):
 def setUp(self):
  self.c=sqlite3.connect(":memory:"); self.c.row_factory=sqlite3.Row; init_schema(self.c)
 def tearDown(self): self.c.close()
 def test_crud_is_independent_from_watchlist(self):
  item=add_universe_item(self.c,market="GPW",ticker="ABC",name="ABC SA")
  self.assertEqual(list_universe(self.c)["enabled_count"],1)
  self.assertEqual(update_universe_item(self.c,item["id"],favorite=True)["favorite"],1)
  delete_universe_item(self.c,item["id"]); self.assertEqual(list_universe(self.c)["total"],0)
 def test_import_preview_and_apply(self):
  self.c.execute("INSERT INTO watchlist(ticker,name,market,currency,enabled,group_name) VALUES('XYZ','XYZ SA','GPW','PLN',1,'WIG20')"); self.c.commit()
  preview=import_universe(self.c,source="GROUP",group="WIG20",preview=True); self.assertEqual(preview["new_count"],1); self.assertEqual(list_universe(self.c)["total"],0)
  result=import_universe(self.c,source="GROUP",group="WIG20",preview=False); self.assertEqual(result["imported_count"],1)
