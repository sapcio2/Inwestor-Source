import unittest
import app.api.internal as m
class API:
    connection=object()
    def portfolio_summary(self, *, user_id=None): return {"summary":{"value_pln":100000.0,"available_cash_pln":1000.0}}
class T(unittest.TestCase):
    def test_weight_from_value(self):
        old=m._rc181f_aggregate_portfolio_position
        try:
            m._rc181f_aggregate_portfolio_position=lambda *a,**k:{"shares":1800.0,"value_pln":11070.0,"average_price":5.99,"position_weight_pct":None,"account_count":2,"account_types":["IKE","ZWYKŁY"],"accounts":[],"source":"VALUED_POSITIONS"}
            r=m._rc181e_portfolio_context(API(),{"portfolio_health":None},"GPW","OPM")
        finally:
            m._rc181f_aggregate_portfolio_position=old
        self.assertAlmostEqual(r["current_weight_pct"],11.07,places=2)
        self.assertEqual(r["detected_quantity"],1800.0)
