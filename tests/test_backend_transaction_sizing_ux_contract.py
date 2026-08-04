from types import SimpleNamespace
import unittest

from app.backend.ai_advisor import build_ai_advisor_response


class TransactionSizingBackendUXContractTests(unittest.TestCase):
    def test_watch_diagnostics_are_serialized(self):
        sizing = SimpleNamespace(
            ticker="OPM",
            status="WATCH",
            suggested_quantity=0,
            suggested_amount=0.0,
            standard_amount=7314.22,
            regime_adjusted_amount=4037.45,
            max_position_amount=21942.67,
            available_cash=23919.61,
            cash_after_purchase=23919.61,
            cash_pct_after_purchase=16.35,
            position_weight_after_pct=0.0,
            position_size_pct=60,
            blocking_reason="Wymagany bufor gotówki blokuje zakup.",
            summary="Test.",
            max_affordable_amount=0.0,
            missing_cash_for_standard_amount=7314.22,
            standard_amount_usage_pct=0.0,
            required_cash_buffer_amount=36571.12,
            missing_cash_to_start_purchase=12751.51,
        )
        snapshot = SimpleNamespace(
            generated_at="2026-08-04T20:00:00+00:00",
            portfolio_health=None,
            market_context=None,
            ai_advisor=SimpleNamespace(
                headline="Test",
                summary="Test",
                primary=None,
                opportunity=None,
                risk=None,
                recommendations=(),
                transaction_sizing=sizing,
            ),
        )

        data = build_ai_advisor_response(snapshot)

        self.assertEqual(
            data["transaction_sizing"]["max_affordable_amount"],
            0.0,
        )
        self.assertEqual(
            data["transaction_sizing"]["required_cash_buffer_amount"],
            36571.12,
        )
        self.assertEqual(
            data["transaction_sizing"]["missing_cash_to_start_purchase"],
            12751.51,
        )


if __name__ == "__main__":
    unittest.main()
