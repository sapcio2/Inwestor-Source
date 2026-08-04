from types import SimpleNamespace
import unittest

from app.intelligence.transaction_sizing_engine import (
    TransactionSizingEngine,
)


class TransactionSizingCashGapCalculationTests(unittest.TestCase):
    def setUp(self):
        self.engine = TransactionSizingEngine()

    def build(self, price):
        return self.engine.build(
            ticker="OPM",
            current_price=price,
            score=84,
            confidence=100,
            risk="LOW",
            portfolio_value=146284.46,
            available_cash=23919.61,
            positions=(),
            market_regime=SimpleNamespace(
                position_size_pct=60,
                cash_target_min_pct=25,
            ),
        )

    def test_required_buffer_is_rounded_financially(self):
        result = self.build(50.0)
        self.assertEqual(result.required_cash_buffer_amount, 36571.12)

    def test_gap_to_buffer_excludes_purchase_price(self):
        result = self.build(50.0)
        self.assertAlmostEqual(
            result.required_cash_buffer_amount
            - result.available_cash,
            12651.51,
            places=2,
        )

    def test_gap_to_start_purchase_includes_one_share(self):
        result = self.build(50.0)
        self.assertEqual(
            result.missing_cash_to_start_purchase,
            12701.51,
        )

    def test_gap_changes_with_share_price(self):
        result = self.build(100.0)
        self.assertEqual(
            result.missing_cash_to_start_purchase,
            12751.51,
        )


if __name__ == "__main__":
    unittest.main()
