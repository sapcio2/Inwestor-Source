import sqlite3, unittest
from app.services.gpw_dividend_history import sync_gpw_dividend_history
from app.services.dividend_history import build_dividend_market_history
class T(unittest.TestCase):
 def db(self):
  c=sqlite3.connect(":memory:"); c.row_factory=sqlite3.Row
  c.execute("CREATE TABLE dividend_history_external(id INTEGER PRIMARY KEY,ticker TEXT NOT NULL,company_name TEXT NOT NULL DEFAULT '',ex_date TEXT NOT NULL,payment_date TEXT NOT NULL DEFAULT '',amount_per_share REAL NOT NULL DEFAULT 0,currency TEXT NOT NULL DEFAULT '',source TEXT NOT NULL,updated_at TEXT NOT NULL,UNIQUE(ticker,ex_date,source))")
  return c
 def test_all_provider_rows_are_stored_not_only_holdings(self):
  c=self.db(); rows=[{"ticker":"AAA","company_name":"A","last_buy_with_right":"2025-06-01","payment_date":"2025-06-10","amount_per_share":1,"currency":"PLN"},{"ticker":"BBB","company_name":"B","last_buy_with_right":"2025-07-01","payment_date":"2025-07-10","amount_per_share":2,"currency":"PLN"}]
  r=sync_gpw_dividend_history(c,years=[2025],fetcher=lambda y:rows); self.assertEqual(r["stored"],2); self.assertEqual(c.execute("select count(*) from dividend_history_external where source='BANKIER'").fetchone()[0],2)
 def test_history_marks_bankier_semantics(self):
  c=self.db(); sync_gpw_dividend_history(c,years=[2025],fetcher=lambda y:[{"ticker":"AAA","company_name":"A","last_buy_with_right":"2025-06-01","payment_date":"2025-06-10","amount_per_share":1,"currency":"PLN"}]); h=build_dividend_market_history(c); self.assertIn("BANKIER",h["sources"]); self.assertIn("last_buy",str(h["semantics"]).lower())
if __name__=='__main__': unittest.main()
