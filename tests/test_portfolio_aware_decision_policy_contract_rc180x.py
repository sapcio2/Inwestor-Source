import unittest
from pathlib import Path


class PortfolioAwareDecisionPolicyContractRC180X(unittest.TestCase):
    def test_analytics_overweight_is_not_reduce(self):
        text = Path("app/decision/analytics_engine.py").read_text(encoding="utf-8")
        start = text.index("def _decision(")
        end = text.index("\ndef ", start + 5)
        fn = text[start:end]
        self.assertIn('if weight_pct > max_position_pct * 1.25:', fn)
        self.assertIn('return "NIE ZWIĘKSZAJ"', fn)

    def test_intelligent_portfolio_reduce_requires_strategy_signal(self):
        text = Path("app/decision/intelligent_portfolio.py").read_text(encoding="utf-8")
        start = text.index("def _priority_action(")
        end = text.index("\ndef ", start + 5)
        fn = text[start:end]
        self.assertIn('signal == "CEL / REDUKUJ"', fn)
        self.assertIn('return "ROZWAŻ REDUKCJĘ"', fn)
        self.assertIn('if weight_pct > max_weight_pct:', fn)
        self.assertIn('return "NIE ZWIĘKSZAJ"', fn)

    def test_decision_center_still_normalizes_reduce_as_sell(self):
        text = Path("app/backend/decision_center.py").read_text(encoding="utf-8")
        self.assertIn('"REDUCE": "SELL"', text)


if __name__ == "__main__":
    unittest.main()
