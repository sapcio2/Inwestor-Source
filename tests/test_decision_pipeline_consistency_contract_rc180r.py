from pathlib import Path
import unittest

class DecisionPipelineConsistencyContractTests(unittest.TestCase):
    def test_shared_guard_exists(self):
        t=Path("app/backend/decision_pipeline_guard.py").read_text(encoding="utf-8")
        self.assertIn("def apply_decision_pipeline_guard",t)
        self.assertIn("hard_financial_risk",t)

    def test_three_layers_use_shared_guard(self):
        for p in ("app/backend/composite_rating_prioritization.py",
                  "app/backend/composite_decision_details.py",
                  "app/backend/composite_action_queue.py"):
            self.assertIn("apply_decision_pipeline_guard",Path(p).read_text(encoding="utf-8"))

    def test_composite_core_untouched(self):
        t=Path("app/backend/composite_rating.py").read_text(encoding="utf-8")
        self.assertNotIn("decision_pipeline_guard",t)
        self.assertIn('"VALUATION": 0.30',t)
        self.assertIn('"FINANCIAL_HEALTH": 0.30',t)

    def test_auto_trading_off(self):
        self.assertIn('"automatic_trading": False',Path("app/backend/composite_action_queue.py").read_text(encoding="utf-8"))
        self.assertIn('"automatic_trading": False',Path("app/backend/composite_decision_details.py").read_text(encoding="utf-8"))
