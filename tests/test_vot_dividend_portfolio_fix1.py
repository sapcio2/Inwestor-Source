import sqlite3
import unittest
from app.services.dividend_forecast import build_dividend_forecast
from app.services.gpw_dividend_provider import parse_gpw_dividend_html

class VotDividendPortfolioFix1Tests(unittest.TestCase):
    def test_bankier_votum_maps_to_vot(self):
        html = "<table><tr><th>Spółka</th><th>Dzień dywidendy</th><th>Dywidenda</th><th>Status</th><th>Dzień wypłaty</th></tr><tr><td><a href=/gielda/notowania/akcje/VOTUM>VOTUM</a></td><td>19.10.2026</td><td>2,50 zł</td><td>PLANOWANE</td><td>28.10.2026</td></tr></table>"
        self.assertEqual(parse_gpw_dividend_html(html)[0]["ticker"], "VOT")

    def test_vot_owned_forecast(self):
        c=sqlite3.connect(":memory:")
        c.row_factory=sqlite3.Row
        c.execute("CREATE TABLE calendar_events(id INTEGER PRIMARY KEY,ticker TEXT,company_name TEXT,event_type TEXT,event_date TEXT,payment_date TEXT,amount_per_share REAL,currency TEXT,status TEXT,source TEXT,notes TEXT)")
        c.execute("INSERT INTO calendar_events(ticker,company_name,event_type,event_date,payment_date,amount_per_share,currency,status,source) VALUES(?,?,?,?,?,?,?,?,?)", ("VOT","VOTUM","DYWIDENDA — PRAWO","2026-10-19","2026-10-28",2.5,"PLN","PLANOWANE","BANKIER"))
        pos=[{"ticker":"VOT","name":"Votum","market":"GPW","account_number":"54695441","account_type":"ZWYKŁY","shares":200}]
        x=build_dividend_forecast(c,user_id=1,positions=pos,today="2026-09-27")["items"][0]
        self.assertTrue(x["owned"])
        self.assertEqual(x["expected_gross"],500.0)

if __name__=="__main__":
    unittest.main()
