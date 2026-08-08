import unittest

from app.decision.analytics_engine import _decision
from app.decision.intelligent_portfolio import _priority_action


class PortfolioAwareDecisionPolicyRC180X(unittest.TestCase):
    def test_overweight_alone_blocks_increasing_not_reduce(self):
        result = _decision(
            total=80,
            confidence=90,
            signal="CZEKAJ",
            risk_score=70,
            weight_pct=16,
            max_position_pct=12,
        )
        self.assertEqual(result, "NIE ZWIĘKSZAJ")

    def test_take_profit_signal_plus_weight_can_consider_reduce(self):
        result, priority = _priority_action(
            opportunity_category="OBSERWUJ",
            signal="CEL / REDUKUJ",
            capital_amount=0,
            weight_pct=10,
            max_weight_pct=12,
            event_days=14,
            risk_score=70,
            confidence=90,
            valuation_margin=0,
        )
        self.assertEqual(result, "ROZWAŻ REDUKCJĘ")
        self.assertGreaterEqual(priority, 90)

    def test_overweight_without_sell_thesis_is_not_reduce(self):
        result, _ = _priority_action(
            opportunity_category="OBSERWUJ",
            signal="CZEKAJ",
            capital_amount=0,
            weight_pct=14,
            max_weight_pct=12,
            event_days=14,
            risk_score=70,
            confidence=90,
            valuation_margin=0,
        )
        self.assertEqual(result, "NIE ZWIĘKSZAJ")


if __name__ == "__main__":
    unittest.main()
