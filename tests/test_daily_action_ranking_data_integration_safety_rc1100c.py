import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
JS = (ROOT / "app/frontend/composite_decision_details.js").read_text(encoding="utf-8")

class T(unittest.TestCase):
    def test_adapter_is_read_only(self):
        start = JS.index("function normalizeDailyActionRankingRecords(records)")
        end = JS.index("function rankDailyActionItems(items)", start)
        block = JS[start:end]
        for forbidden in ("fetch(", "recordDecisionRecheck(", "refreshMarketData", "refreshFundamental", "placeOrder(", "executeOrder("):
            self.assertNotIn(forbidden, block)

    def test_no_decision_rewrite(self):
        start = JS.index("function normalizeDailyActionRankingRecords(records)")
        end = JS.index("function rankDailyActionItems(items)", start)
        block = JS[start:end]
        self.assertNotIn("priority_action =", block)
        self.assertNotIn("decision =", block)

    def test_previous_contract_remains(self):
        for token in ("decisionDailyActionSummary", "rankDailyActionItems", "renderDailyActionRanking", "BRAK PILNEJ AKCJI", "OBSERWUJ", "WYMAGA UWAGI"):
            self.assertIn(token, JS)

if __name__ == "__main__":
    unittest.main()
