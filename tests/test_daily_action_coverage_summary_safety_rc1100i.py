
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
JS = (ROOT / "app/frontend/composite_decision_details.js").read_text(encoding="utf-8")

class T(unittest.TestCase):
    def test_summary_is_read_only(self):
        start = JS.index("function dailyActionCoverageSummary(items)")
        end = JS.index("function rankDailyActionItems(items)", start)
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

    def test_summary_does_not_rewrite_decision(self):
        start = JS.index("function dailyActionCoverageSummary(items)")
        end = JS.index("function rankDailyActionItems(items)", start)
        block = JS[start:end]
        self.assertNotIn("priority_action =", block)
        self.assertNotIn("decision =", block)

    def test_summary_reuses_existing_ranking_contract(self):
        start = JS.index("function dailyActionCoverageSummary(items)")
        end = JS.index("function rankDailyActionItems(items)", start)
        block = JS[start:end]
        self.assertIn("rankDailyActionItems(items)", block)

    def test_previous_quality_contract_remains(self):
        for token in (
            "dailyActionHistoryCoverage",
            "dailyActionSourceQuality",
            "BRAK HISTORII",
            "SOURCE_ONLY",
        ):
            self.assertIn(token, JS)

if __name__ == "__main__":
    unittest.main()
