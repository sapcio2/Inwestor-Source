from pathlib import Path
import unittest

class DecisionConvictionContractRC180UTests(unittest.TestCase):
    def test_isolated_engine_exists(self):
        t=Path("app/backend/decision_conviction.py").read_text(encoding="utf-8")
        self.assertIn("def calculate_decision_conviction",t)
        self.assertIn("hard_financial_risk",t)

    def test_decision_details_uses_engine(self):
        t=Path("app/backend/composite_decision_details.py").read_text(encoding="utf-8")
        self.assertIn("calculate_decision_conviction",t)
        self.assertIn('"conviction_score"',t)

    def test_composite_rating_engine_untouched(self):
        t=Path("app/backend/composite_rating.py").read_text(encoding="utf-8")
        self.assertNotIn("decision_conviction",t)
        self.assertIn('"VALUATION": 0.30',t)

    def test_frontend_renders_conviction(self):
        t=Path("app/frontend/composite_decision_details.js").read_text(encoding="utf-8")
        self.assertIn("decision-details__conviction",t)
        self.assertIn("Siła okazji",t)

    def test_automatic_trading_off(self):
        t=Path("app/backend/composite_decision_details.py").read_text(encoding="utf-8")
        self.assertIn('"automatic_trading": False',t)

if __name__=="__main__":
    unittest.main()
