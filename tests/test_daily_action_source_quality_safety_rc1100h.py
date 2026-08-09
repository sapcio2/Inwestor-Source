
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
JS = (ROOT / "app/frontend/composite_decision_details.js").read_text(encoding="utf-8")

class T(unittest.TestCase):
    def test_quality_layer_is_read_only(self):
        start = JS.index("function dailyActionHistoryCoverage(history)")
        end = JS.index("function renderDailyActionRanking", start)
        block = JS[start:end]
        for forbidden in (
            "fetch(",
            "recordDecisionRecheck(",
            "refreshMarketData",
            "refreshFundamental",
            "placeOrder(",
            "executeOrder(",
        ):
            self.assertNotIn(forbidden, block)

    def test_quality_layer_does_not_rewrite_decisions(self):
        start = JS.index("function dailyActionHistoryCoverage(history)")
        end = JS.index("function renderDailyActionRanking", start)
        block = JS[start:end]
        self.assertNotIn("priority_action =", block)
        self.assertNotIn("decision =", block)

    def test_source_only_changes_presentation_not_daily_action_engine(self):
        start = JS.index("function rankDailyActionItems(items)")
        end = JS.index("function renderDailyActionRanking", start)
        block = JS[start:end]
        self.assertIn("decisionDailyActionSummary(history)", block)
        self.assertIn("dailyActionSourceQuality", block)

    def test_previous_source_feed_contract_remains(self):
        for token in (
            "dailyActionSourceRegistry",
            "dailyActionCombinedDecisionRecords",
            "inwestor:daily-action-source-records",
        ):
            self.assertIn(token, JS)

if __name__ == "__main__":
    unittest.main()
