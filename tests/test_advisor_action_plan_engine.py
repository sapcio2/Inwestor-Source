from types import SimpleNamespace
import unittest

from app.intelligence.advisor_action_plan_engine import (
    AdvisorActionPlanEngine,
)


class AdvisorActionPlanEngineTests(unittest.TestCase):
    def setUp(self):
        self.engine = AdvisorActionPlanEngine()

    def sizing(self, status, **extra):
        data = {
            "status": status,
            "suggested_quantity": 10,
            "suggested_amount": 1000.0,
            "missing_cash_to_start_purchase": 12500.0,
            "required_cash_buffer_amount": 36500.0,
            "blocking_reason": "Aktywny bloker.",
        }
        data.update(extra)
        return SimpleNamespace(**data)

    def test_ready_plan(self):
        result = self.engine.build(
            transaction_sizing=self.sizing("READY"),
        )
        self.assertEqual(result.status, "READY")
        self.assertEqual(len(result.steps), 3)
        self.assertIn("pierwszą transzę", result.steps[0].title)

    def test_reduced_plan(self):
        result = self.engine.build(
            transaction_sizing=self.sizing("REDUCED"),
        )
        self.assertEqual(result.status, "REDUCED")
        self.assertIn("zmniejszoną transzę", result.steps[0].title)

    def test_watch_plan(self):
        result = self.engine.build(
            transaction_sizing=self.sizing("WATCH"),
        )
        self.assertEqual(result.status, "WATCH")
        self.assertEqual(len(result.steps), 4)
        self.assertIn("12500.00 PLN", result.steps[1].detail)

    def test_blocked_plan(self):
        result = self.engine.build(
            transaction_sizing=self.sizing("BLOCKED"),
        )
        self.assertEqual(result.status, "BLOCKED")
        self.assertIn("Aktywny bloker", result.steps[1].detail)

    def test_insufficient_data_plan(self):
        result = self.engine.build(
            transaction_sizing=self.sizing("INSUFFICIENT_DATA"),
        )
        self.assertEqual(result.status, "INSUFFICIENT_DATA")
        self.assertEqual(len(result.steps), 3)

    def test_missing_sizing_returns_none(self):
        self.assertIsNone(
            self.engine.build(transaction_sizing=None)
        )


if __name__ == "__main__":
    unittest.main()
