import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
JS = (ROOT / "app/frontend/composite_decision_details.js").read_text(encoding="utf-8")

class DailyActionHistoryWiringHotfixSafetyTests(unittest.TestCase):
    def test_wiring_is_frontend_only_and_has_no_side_effects(self):
        start = JS.index("export function renderCompositeDecisionDetails(root, data, history = null)")
        end = JS.index("  const components =", start)
        block = JS[start:end].lower()
        for forbidden in ("fetch(", "localstorage", "sessionstorage", "placeorder(", "executeorder(", "sqlite", "buying_power"):
            self.assertNotIn(forbidden, block)

    def test_history_is_not_mutated(self):
        start = JS.index("export function renderCompositeDecisionDetails(root, data, history = null)")
        end = JS.index("  const components =", start)
        block = JS[start:end]
        self.assertNotIn(".push(", block)
        self.assertNotIn(".splice(", block)
        self.assertNotIn(".sort(", block)

if __name__ == "__main__":
    unittest.main()
