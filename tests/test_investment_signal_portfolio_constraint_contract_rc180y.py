from pathlib import Path
import unittest

class T(unittest.TestCase):
    def test_backend_contract(self):
        t=Path("app/backend/decision_center.py").read_text(encoding="utf-8")
        self.assertIn("def _investment_action(",t)
        self.assertIn("def _portfolio_policy(",t)
        self.assertIn("def _final_guidance(",t)
        self.assertIn('"investment_action": investment_action',t)
        self.assertIn('"portfolio_constraint": portfolio_policy["portfolio_constraint"]',t)

    def test_reduce_compat(self):
        t=Path("app/backend/decision_center.py").read_text(encoding="utf-8")
        self.assertIn('"REDUCE": "SELL"',t)
        self.assertIn('"REDUCE": "REDUCE"',t)

    def test_schema_fields(self):
        t=Path("app/backend/schemas.py").read_text(encoding="utf-8")
        for f in ("investment_action:","portfolio_constraint:","portfolio_action:","current_weight_pct:","max_weight_pct:","final_guidance:","event_context:"):
            self.assertIn(f,t)

if __name__=="__main__":
    unittest.main()
