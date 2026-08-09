import unittest
from app.backend.fair_value import _apply_fair_value_reliability_guard_rc181h

class T(unittest.TestCase):
    def test_zero_price_safe(self):
        m=[{"model":"EARNINGS_MULTIPLE","fair_value":100.0,"weight":35}]
        g,_,meta=_apply_fair_value_reliability_guard_rc181h(m,[],0)
        self.assertEqual(g[0]["fair_value"],100.0)
        self.assertEqual(meta["confidence_penalty"],0)

    def test_unknown_model_safe(self):
        m=[{"model":"CUSTOM","fair_value":999.0,"weight":99}]
        g,_,_=_apply_fair_value_reliability_guard_rc181h(m,[],10.0)
        self.assertEqual(g,m)
