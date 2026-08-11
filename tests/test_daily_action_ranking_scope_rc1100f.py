
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
JS = (ROOT / "app/frontend/composite_decision_details.js").read_text(encoding="utf-8")


class DailyActionRankingScopeRC1100FTests(unittest.TestCase):
    def test_source_registry_helpers_exist(self):
        for token in (
            "const dailyActionSourceRegistry = new Map();",
            "function normalizeDailyActionSourceName(source)",
            "function registerDailyActionSourceRecords(source, records)",
            "function clearDailyActionSourceRecords(source)",
            "function dailyActionSourceSnapshot()",
            "function dailyActionCombinedDecisionRecords()",
        ):
            self.assertIn(token, JS)

    def test_source_records_are_normalized_with_existing_adapter(self):
        self.assertIn("normalizeDailyActionRankingRecords(records)", JS)

    def test_combined_scope_includes_live_decision_center_records(self):
        self.assertIn("for (const record of dailyActionLiveRegistry.values())", JS)
        self.assertIn('pushRecord(record, "decision-center");', JS)

    def test_combined_scope_includes_external_sources(self):
        self.assertIn("for (const [source, records] of dailyActionSourceRegistry.entries())", JS)
        self.assertIn("pushRecord(record, source);", JS)

    def test_combined_scope_deduplicates_by_symbol(self):
        self.assertIn("seen.has(symbol)", JS)
        self.assertIn("seen.add(symbol);", JS)

    def test_live_ranking_uses_combined_scope(self):
        self.assertIn("dailyActionCombinedDecisionRecords()", JS)
        start = JS.index('function renderDailyActionLiveRanking(limit = 5, activeSymbol = "")')
        end = JS.index("function normalizeDailyActionRankingRecords", start)
        block = JS[start:end]
        self.assertIn("dailyActionCombinedDecisionRecords()", block)


if __name__ == "__main__":
    unittest.main()
