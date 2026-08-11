import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
JS = (ROOT / "app/frontend/composite_decision_details.js").read_text(encoding="utf-8")


class DailyActionRegistryWiringHotfixTests(unittest.TestCase):
    def test_composite_details_registers_data_with_history(self):
        start = JS.index(
            "export function renderCompositeDecisionDetails(root, data, history = null)"
        )
        end = JS.index("  const components =", start)
        block = JS[start:end]

        self.assertIn("Array.isArray(history?.items)", block)
        self.assertIn("history.items", block)
        self.assertIn("registerDailyActionLiveDecision({", block)
        self.assertIn("...data,", block)
        self.assertIn("history: dailyActionHistory", block)

    def test_registry_function_still_exists(self):
        self.assertIn("function registerDailyActionLiveDecision(details)", JS)
        self.assertIn("dailyActionLiveRegistry.set(record.symbol, record);", JS)

    def test_render_still_registers_before_main_dom_render(self):
        start = JS.index(
            "export function renderCompositeDecisionDetails(root, data, history = null)"
        )
        register = JS.index("registerDailyActionLiveDecision({", start)
        root_guard = JS.index("if (!root) return;", start)
        self.assertLess(register, root_guard)


if __name__ == "__main__":
    unittest.main()
