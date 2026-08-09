import unittest
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
JS = (ROOT / "app/frontend/composite_decision_details.js").read_text(encoding="utf-8")
CSS = (ROOT / "app/frontend/styles.css").read_text(encoding="utf-8")

class T(unittest.TestCase):
    def test_live_registry_helpers_exist(self):
        for token in (
            "const dailyActionLiveRegistry = new Map();",
            "function dailyActionRecordFromDecisionDetails(details)",
            "function registerDailyActionLiveDecision(details)",
            "function dailyActionLiveDecisionRecords()",
            "function renderDailyActionLiveRanking(limit = 5)",
        ):
            self.assertIn(token, JS)

    def test_record_adapter_accepts_common_shapes(self):
        for token in (
            "details?.symbol",
            "details?.ticker",
            "details?.instrument?.symbol",
            "details?.decision_history",
            "details?.decisionHistory",
            "details?.timeline",
            "details?.decision_history_timeline",
        ):
            self.assertIn(token, JS)

    def test_registry_deduplicates_by_symbol(self):
        self.assertIn("dailyActionLiveRegistry.set(record.symbol, record);", JS)

    def test_live_ranking_reuses_adapter(self):
        self.assertIn("renderDailyActionRankingFromDecisionRecords(", JS)
        self.assertIn("dailyActionLiveDecisionRecords()", JS)

    def test_render_path_registers_current_details(self):
        self.assertRegex(
            JS,
            r"renderCompositeDecisionDetails\s*\([^)]*\)\s*\{\s*registerDailyActionLiveDecision\(",
        )

    def test_live_ranking_is_rendered_before_daily_summary(self):
        ranking = JS.index("${renderDailyActionLiveRanking(5)}")
        daily = JS.index("${renderDecisionDailyActionSummary(history)}", ranking)
        self.assertLess(ranking, daily)

    def test_styles_exist(self):
        self.assertIn(".daily-action-ranking[data-daily-action-ranking]", CSS)

if __name__ == "__main__":
    unittest.main()
