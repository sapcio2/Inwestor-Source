from types import SimpleNamespace
import unittest

from app.intelligence.transaction_sizing_engine import (
    TransactionSizingEngine,
)


class TransactionSizingEngineTests(unittest.TestCase):
    def setUp(self):
        self.engine = TransactionSizingEngine()

    def test_ready_transaction_uses_full_regime_size(self):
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
        self.assertEqual(result.suggested_quantity, 100)
        self.assertEqual(result.suggested_amount, 5000.0)

    def test_regime_reduces_transaction(self):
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
                position_size_pct=60,
                cash_target_min_pct=10,
            ),
        )

        self.assertEqual(result.status, "REDUCED")
        self.assertEqual(result.suggested_quantity, 60)

    def test_cash_buffer_limits_transaction(self):
        result = self.engine.build(
            ticker="OPM",
            current_price=100.0,
            score=100,
            confidence=100,
            risk="LOW",
            portfolio_value=100000.0,
            available_cash=12000.0,
            positions=(),
            market_regime=SimpleNamespace(
                position_size_pct=100,
                cash_target_min_pct=10,
            ),
        )

        self.assertEqual(result.suggested_quantity, 20)
        self.assertEqual(result.cash_after_purchase, 10000.0)

    def test_position_limit_blocks_purchase(self):
        result = self.engine.build(
            ticker="OPM",
            current_price=100.0,
            score=100,
            confidence=100,
            risk="LOW",
            portfolio_value=100000.0,
            available_cash=30000.0,
            positions=(
                SimpleNamespace(ticker="OPM", value_pln=15000.0),
            ),
            market_regime=SimpleNamespace(
                position_size_pct=100,
                cash_target_min_pct=10,
            ),
        )

        self.assertEqual(result.status, "WATCH")
        self.assertIn("udziału pozycji", result.blocking_reason)

    def test_existing_blocker_blocks_sizing(self):
        result = self.engine.build(
            ticker="OPM",
            current_price=50.0,
            portfolio_value=100000.0,
            available_cash=30000.0,
            blocking_reason="Krytycznie niski poziom gotówki.",
        )

        self.assertEqual(result.status, "BLOCKED")
        self.assertEqual(result.suggested_quantity, 0)

    def test_watch_preserves_real_cash_percentage(self):
        result = self.engine.build(
            ticker="OPM",
            current_price=100.0,
            score=100,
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
        self.assertEqual(result.cash_after_purchase, 23919.61)
        self.assertAlmostEqual(result.cash_pct_after_purchase, 16.35, places=2)
        self.assertIn("23919.61 PLN", result.summary)
        self.assertAlmostEqual(
            result.required_cash_buffer_amount,
            36571.12,
            places=2,
        )
        self.assertAlmostEqual(
            result.missing_cash_to_start_purchase,
            12751.51,
            places=2,
        )
        self.assertIn(
            "nie ma wolnej kwoty ponad wymagany bufor",
            result.summary,
        )

    def test_missing_price_is_insufficient_data(self):
        result = self.engine.build(
            ticker="OPM",
            current_price=0.0,
            portfolio_value=100000.0,
            available_cash=30000.0,
        )

        self.assertEqual(result.status, "INSUFFICIENT_DATA")


if __name__ == "__main__":
    unittest.main()
