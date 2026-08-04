from types import SimpleNamespace
import unittest

from app.intelligence.transaction_sizing_engine import (
    TransactionSizingEngine,
)


class TransactionSizingUXPolishRegressionTests(unittest.TestCase):
    def setUp(self):
        self.engine = TransactionSizingEngine()

    def test_successful_transaction_keeps_missing_cash_diagnostic(self):
        result = self.engine.build(
            ticker="OPM",
            current_price=50.0,
            score=100,
            confidence=100,
            risk="LOW",
            portfolio_value=100000.0,
            available_cash=30000.0,
            positions=(),
            market_regime=SimpleNamespace(
                position_size_pct=100,
                cash_target_min_pct=10,
            ),
        )

        self.assertEqual(result.status, "READY")
        self.assertEqual(result.suggested_amount, 5000.0)
        self.assertEqual(
            result.missing_cash_for_standard_amount,
            0.0,
        )

    def test_watch_rounds_required_buffer_predictably(self):
        result = self.engine.build(
            ticker="OPM",
            current_price=50.0,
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

        self.assertEqual(result.status, "WATCH")
        self.assertEqual(result.required_cash_buffer_amount, 36571.12)
        self.assertEqual(result.missing_cash_to_start_purchase, 12701.51)


if __name__ == "__main__":
    unittest.main()
