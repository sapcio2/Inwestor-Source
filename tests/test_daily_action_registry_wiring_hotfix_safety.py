import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
JS = (ROOT / "app/frontend/composite_decision_details.js").read_text(encoding="utf-8")


class DailyActionRegistryWiringHotfixSafetyTests(unittest.TestCase):
    def test_wiring_change_is_local(self):
        start = JS.index(
            "export function renderCompositeDecisionDetails(root, data, history = null)"
        )
        end = JS.index("  const components =", start)
        block = JS[start:end]

        self.assertIn("registerDailyActionLiveDecision({", block)
        self.assertIn("history: dailyActionHistory", block)

        for forbidden in (
            "fetch(",
            "localStorage",
            "sessionStorage",
            "placeOrder(",
            "executeOrder(",
            "sqlite",
            "available_cash",
            "buying_power",
        ):
            self.assertNotIn(forbidden, block)

    def test_history_is_read_only_in_wiring_block(self):
        start = JS.index(
            "export function renderCompositeDecisionDetails(root, data, history = null)"
        )
        end = JS.index("  const components =", start)
        block = JS[start:end]

        for forbidden in (".push(", ".splice(", ".sort(", ".reverse("):
            self.assertNotIn(forbidden, block)

    def test_original_decision_payload_is_preserved(self):
        start = JS.index(
            "export function renderCompositeDecisionDetails(root, data, history = null)"
        )
        end = JS.index("  const components =", start)
        block = JS[start:end]
        self.assertIn("...data,", block)


if __name__ == "__main__":
    unittest.main()
