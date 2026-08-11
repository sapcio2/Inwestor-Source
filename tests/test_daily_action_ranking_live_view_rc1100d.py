import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
JS = (ROOT / "app/frontend/composite_decision_details.js").read_text(encoding="utf-8")


class T(unittest.TestCase):
    def test_render_path_registers_current_details(self):
        start = JS.index(
            "export function renderCompositeDecisionDetails(root, data, history = null)"
        )
        end = JS.index("  const components =", start)
        block = JS[start:end]

        self.assertIn("registerDailyActionLiveDecision({", block)
        self.assertIn("...data,", block)
        self.assertIn("history: dailyActionHistory", block)

    def test_live_registry_foundation_remains_present(self):
        self.assertIn("const dailyActionLiveRegistry = new Map();", JS)
        self.assertIn("function registerDailyActionLiveDecision(details)", JS)
        self.assertIn("function dailyActionLiveDecisionRecords()", JS)

    def test_live_ranking_still_uses_combined_records(self):
        self.assertIn('function renderDailyActionLiveRanking(limit = 5, activeSymbol = "")', JS)
        self.assertIn("dailyActionCombinedDecisionRecords()", JS)


if __name__ == "__main__":
    unittest.main()
