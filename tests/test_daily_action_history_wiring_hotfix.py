import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
JS = (ROOT / "app/frontend/composite_decision_details.js").read_text(encoding="utf-8")

class DailyActionHistoryWiringHotfixTests(unittest.TestCase):
    def test_render_uses_history_items_for_daily_action(self):
        start = JS.index("export function renderCompositeDecisionDetails(root, data, history = null)")
        end = JS.index("  const components =", start)
        block = JS[start:end]
        self.assertIn("Array.isArray(history?.items)", block)
        self.assertIn("history.items", block)
        self.assertIn("registerDailyActionLiveDecision({", block)
        self.assertIn("history: dailyActionHistory", block)

    def test_existing_data_history_fallback_remains(self):
        start = JS.index("export function renderCompositeDecisionDetails(root, data, history = null)")
        end = JS.index("  const components =", start)
        block = JS[start:end]
        self.assertIn("Array.isArray(data?.history)", block)
        self.assertIn("data.history", block)

    def test_live_registry_still_receives_decision_data(self):
        start = JS.index("export function renderCompositeDecisionDetails(root, data, history = null)")
        end = JS.index("  const components =", start)
        block = JS[start:end]
        self.assertIn("...data,", block)

if __name__ == "__main__":
    unittest.main()
