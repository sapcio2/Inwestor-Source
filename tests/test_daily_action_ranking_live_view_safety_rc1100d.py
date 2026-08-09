import unittest
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
JS = (ROOT / "app/frontend/composite_decision_details.js").read_text(encoding="utf-8")

class T(unittest.TestCase):
    def test_live_registry_is_memory_only(self):
        start = JS.index("const dailyActionLiveRegistry = new Map();")
        end = JS.index("function normalizeDailyActionRankingRecords(records)", start)
        block = JS[start:end]
        self.assertNotIn("localStorage", block)
        self.assertNotIn("sessionStorage", block)
        self.assertNotIn("fetch(", block)

    def test_live_registry_does_not_call_actions(self):
        start = JS.index("const dailyActionLiveRegistry = new Map();")
        end = JS.index("function normalizeDailyActionRankingRecords(records)", start)
        block = JS[start:end]
        for forbidden in ("recordDecisionRecheck(", "refreshMarketData", "refreshFundamental", "placeOrder(", "executeOrder("):
            self.assertNotIn(forbidden, block)

    def test_live_registry_does_not_rewrite_decision(self):
        start = JS.index("const dailyActionLiveRegistry = new Map();")
        end = JS.index("function normalizeDailyActionRankingRecords(records)", start)
        block = JS[start:end]
        self.assertNotIn("priority_action =", block)
        self.assertNotIn("decision =", block)

    def test_previous_ranking_contract_remains(self):
        for token in ("normalizeDailyActionRankingRecords", "rankDailyActionItems", "renderDailyActionRanking", "decisionDailyActionSummary"):
            self.assertIn(token, JS)

if __name__ == "__main__":
    unittest.main()
