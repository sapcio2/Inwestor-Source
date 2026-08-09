from types import SimpleNamespace
import unittest
from app.api.internal import _rc181d_market_context, _rc181d_portfolio_context

class Tests(unittest.TestCase):
    def test_market(self):
        s=SimpleNamespace(market_context=SimpleNamespace(
            market_phase="BULLISH", buying_environment="FAVORABLE",
            confidence=88, summary="OK", benchmark="WIG20",
            breadth=SimpleNamespace(state="BROAD_STRENGTH", confidence=90,
                                    summary="OK", advancing_pct=70, above_ma_pct=68)))
        r=_rc181d_market_context(s)
        self.assertEqual(r["market_phase"], "BULLISH")
        self.assertEqual(r["breadth"]["state"], "BROAD_STRENGTH")

    def test_portfolio(self):
        s=SimpleNamespace(decisions=[SimpleNamespace(
            market="GPW", ticker="DCR", portfolio_constraint="POSITION_LIMIT",
            portfolio_constraint_reason="Limit ekspozycji.")])
        r=_rc181d_portfolio_context(s, "GPW", "DCR")
        self.assertEqual(r["portfolio_constraint"], "POSITION_LIMIT")

    def test_no_invention(self):
        s=SimpleNamespace(decisions=[SimpleNamespace(market="GPW", ticker="DCR")])
        self.assertIsNone(_rc181d_portfolio_context(s, "GPW", "DCR"))
