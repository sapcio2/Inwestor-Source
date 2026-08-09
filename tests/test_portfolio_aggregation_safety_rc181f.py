from pathlib import Path
import unittest
class T(unittest.TestCase):
    def test_no_trade_history_fallback_in_active_context(self):
        t=Path("app/api/internal.py").read_text()
        s=t.index("def _rc181e_portfolio_context(")
        e=t.index("class InwestorAPI:",s)
        section=t[s:e]
        self.assertNotIn("_rc181e_trade_position_quantity(",section)
        self.assertIn("_rc181f_aggregate_portfolio_position(",section)
