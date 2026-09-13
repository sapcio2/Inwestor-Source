from __future__ import annotations
import unittest
from types import SimpleNamespace
from app.backend.routes.home_assistant import home_assistant_entities, _ha8_entity_ticker

class API:
    def home_assistant_source_user_id(self,x): return 2
    def portfolio_summary(self,*,user_id):
        return {"summary":{"value_pln":10000,"net_worth_pln":12000,"available_cash_pln":2000,"gain_pln":500,"gain_pct":5,"position_count":1},
        "positions":[{"ticker":"AAPL","ticker_full":"AAPL.US","name":"Apple","market":"USA","currency":"USD","shares":10,"average_price":200,"current_price":230,"value_pln":9000,"unrealized_pln":900,"position_weight_pct":90,"sector":"Technology","quote_time":"2026-09-13"}]}
    def watchlist_items(self,*,enabled_only=True,user_id=None):
        return [{"ticker":"MSFT.US","name":"Microsoft","market":"USA","currency":"USD","current_price":510,"sector":"Technology","quote_time":"2026-09-13","group_name":"Ulubione","notes":"SECRET","buy1":480}]

class T(unittest.TestCase):
    def test_entity_ticker_normalization(self):
        self.assertEqual(_ha8_entity_ticker("AAPL.US","USA"),"AAPL")
        self.assertEqual(_ha8_entity_ticker("PZU.PL","GPW"),"PZU")
        self.assertEqual(_ha8_entity_ticker("NVDA","USA"),"NVDA")

    def test_entities(self):
        x=home_assistant_entities(identity=SimpleNamespace(user={"id":4}),api=API())
        keys={e["entity_key"] for e in x["entities"]}
        self.assertEqual(x["foundation"],"HA8a")
        expected=[
            "inwestor_portfolio_value",
            "inwestor_aapl_usa_price",
            "inwestor_aapl_usa_position_value",
            "inwestor_aapl_usa_profit_loss",
            "inwestor_aapl_usa_return_pct",
            "inwestor_aapl_usa_allocation",
            "inwestor_msft_usa_price",
        ]
        for k in expected:
            self.assertIn(k,keys)
        self.assertNotIn("inwestor_aapl_us_usa_price",keys)
        self.assertNotIn("inwestor_msft_us_usa_price",keys)
        self.assertNotIn("SECRET",repr(x))
        self.assertNotIn("buy1",repr(x))

if __name__=="__main__":
    unittest.main()
