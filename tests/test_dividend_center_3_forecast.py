import sqlite3, unittest
from app.services.dividend_forecast import build_dividend_forecast
class DividendCenter3ForecastTests(unittest.TestCase):
    def test_forecast_accounts_and_gross(self):
        c=sqlite3.connect(":memory:"); c.row_factory=sqlite3.Row
        c.execute("CREATE TABLE calendar_events(id INTEGER PRIMARY KEY,ticker TEXT,company_name TEXT,event_type TEXT,event_date TEXT,payment_date TEXT,amount_per_share REAL,currency TEXT,status TEXT,source TEXT,notes TEXT)")
        c.execute("INSERT INTO calendar_events(ticker,company_name,event_type,event_date,payment_date,amount_per_share,currency,status,source) VALUES('PZU','PZU','DYWIDENDA — PRAWO','2026-09-15','2026-10-08',4.8,'PLN','PLANOWANE','BANKIER')")
        pos=[{"ticker":"PZU","name":"PZU","market":"GPW","account_number":"A","account_type":"ZWYKŁY","shares":50},{"ticker":"PZU","name":"PZU","market":"GPW","account_number":"B","account_type":"IKE","shares":50},{"ticker":"MSFT","market":"USA","shares":2}]
        r=build_dividend_forecast(c,user_id=7,positions=pos,today="2026-09-06")
        self.assertEqual(r["count"],2); self.assertEqual(r["expected_gross_pln"],480.0)
        self.assertEqual({x["account_type"] for x in r["items"]},{"ZWYKŁY","IKE"})
        self.assertTrue(all(x["expected_tax"] is None and x["expected_net"] is None for x in r["items"]))
