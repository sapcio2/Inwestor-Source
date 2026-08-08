import unittest

from app.backend.decision_center import (
    _final_guidance,
    _investment_action,
    _portfolio_policy,
    _normalize_item,
)

class T(unittest.TestCase):
    def test_reduce_preserved(self):
        item={"ticker":"ABC","recommendation":"REDUCE","score":45}
        self.assertEqual(_investment_action(item),"REDUCE")

    def test_legacy_reduce_still_sell(self):
        item={"ticker":"ABC","recommendation":"REDUCE","score":45}
        n=_normalize_item(item,1)
        self.assertEqual(n["recommendation"],"SELL")
        self.assertEqual(n["investment_action"],"REDUCE")

    def test_overweight_hold(self):
        item={"ticker":"ABC","recommendation":"HOLD","score":70,"current_weight_pct":14,"max_weight_pct":12}
        n=_normalize_item(item,1)
        self.assertEqual(n["portfolio_constraint"],"OVERWEIGHT")
        self.assertEqual(n["portfolio_action"],"NO_ADD")
        self.assertEqual(n["final_guidance"],"TRZYMAJ — NIE DOKUPUJ")

    def test_buy_overweight(self):
        item={"ticker":"ABC","recommendation":"BUY","score":80,"current_weight_pct":15,"max_weight_pct":12}
        n=_normalize_item(item,1)
        self.assertEqual(n["investment_action"],"BUY")
        self.assertEqual(n["final_guidance"],"NIE DOKUPUJ — POZYCJA PONAD LIMITEM")
        self.assertNotEqual(n["recommendation"],"SELL")

    def test_sell_and_reduce_guidance(self):
        self.assertEqual(_final_guidance("SELL","ALLOW"),"SPRZEDAJ")
        self.assertEqual(_final_guidance("REDUCE","ALLOW"),"ROZWAŻ CZĘŚCIOWĄ REDUKCJĘ")

    def test_unknown_portfolio(self):
        p=_portfolio_policy({"ticker":"ABC"})
        self.assertEqual(p["portfolio_constraint"],"UNKNOWN")
        self.assertEqual(p["portfolio_action"],"UNKNOWN")

if __name__=="__main__":
    unittest.main()
