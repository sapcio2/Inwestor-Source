import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
JS = (ROOT / "app/frontend/composite_decision_details.js").read_text(encoding="utf-8")

class DailyActionWorkflowInstrumentIsolationHotfixTests(unittest.TestCase):
    def test_render_path_passes_current_ticker(self):
        self.assertIn(
            'renderDailyActionLiveRanking(5, data?.ticker || data?.symbol || "")',
            JS,
        )

    def test_active_symbol_is_threaded_through_helpers(self):
        self.assertIn(
            'function renderDailyActionLiveRanking(limit = 5, activeSymbol = "")',
            JS,
        )
        self.assertIn(
            'function renderDailyActionRankingFromDecisionRecords(records, limit = 5, activeSymbol = "")',
            JS,
        )
        self.assertIn(
            'function renderDailyActionRanking(items, limit = 5, activeSymbol = "")',
            JS,
        )
        self.assertIn(
            "renderDailyActionWorkflowFoundation(items, activeSymbol)",
            JS,
        )

    def test_workflow_prefers_active_symbol(self):
        start = JS.index(
            'function renderDailyActionWorkflowFoundation(items = [], activeSymbol = "")'
        )
        end = JS.index("function renderDailyActionRanking(", start)
        block = JS[start:end]
        self.assertIn(
            "const normalizedActiveSymbol = dailyActionWorkflowSymbol(activeSymbol);",
            block,
        )
        self.assertIn("const activeItem = normalizedActiveSymbol", block)
        self.assertIn("activeItem ||", block)

    def test_ranking_is_not_filtered_to_active_symbol(self):
        start = JS.index(
            'function renderDailyActionRanking(items, limit = 5, activeSymbol = "")'
        )
        end = JS.index("function renderDecisionDailyActionSummary", start)
        block = JS[start:end]
        self.assertIn("const ranked = rankDailyActionItems(items)", block)
        self.assertNotIn("ranked.filter", block)

if __name__ == "__main__":
    unittest.main()
