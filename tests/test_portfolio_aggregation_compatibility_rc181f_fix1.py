from types import SimpleNamespace
import unittest
from app.api.internal import _rc181e_portfolio_context

class FPS:
    def __init__(self,p,s): self.p=p; self.s=s
    def get_positions(self): return list(self.p)
    def get_summary(self): return self.s
class API:
    def __init__(self,p,s): self.portfolio_service=FPS(p,s)

class T(unittest.TestCase):
    def test_below_limit(self):
        api=API([SimpleNamespace(market="GPW",ticker="DCR",position_weight=8.0)],SimpleNamespace(available_cash=1,portfolio_value=100))
        r=_rc181e_portfolio_context(api,SimpleNamespace(portfolio_health=None),"GPW","DCR")
        self.assertEqual(r["current_weight_pct"],8.0)
        self.assertEqual(r["portfolio_constraint"],"OK")
    def test_overweight(self):
        api=API([SimpleNamespace(market="GPW",ticker="DCR",position_weight=18.0)],SimpleNamespace(available_cash=1,portfolio_value=100))
        r=_rc181e_portfolio_context(api,SimpleNamespace(portfolio_health=None),"GPW","DCR")
        self.assertEqual(r["portfolio_constraint"],"OVERWEIGHT")
