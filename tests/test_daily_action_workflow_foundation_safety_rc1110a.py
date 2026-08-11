import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
JS = (ROOT / "app/frontend/composite_decision_details.js").read_text(encoding="utf-8")

class T(unittest.TestCase):
    def test_workflow_foundation_is_read_only(self):
        a = JS.index("function dailyActionWorkflowFoundationState(value)")
        b = JS.index('function renderDailyActionRanking(items, limit = 5, activeSymbol = "")', a)
        block = JS[a:b]

        for forbidden in (
            "fetch(",
            "placeOrder(",
            "executeOrder(",
            "recordDecisionRecheck(",
            "refreshMarketData",
            "refreshFundamental",
            "localStorage",
            "sessionStorage",
        ):
            self.assertNotIn(forbidden, block)

    def test_workflow_foundation_does_not_change_ranking_or_decision(self):
        a = JS.index("function dailyActionWorkflowFoundationState(value)")
        b = JS.index('function renderDailyActionRanking(items, limit = 5, activeSymbol = "")', a)
        block = JS[a:b]
        self.assertNotIn(".sort(", block)
        self.assertNotIn("priority_action =", block)
        self.assertNotIn("decision =", block)
        self.assertNotIn("score =", block)

    def test_previous_rc110_contract_remains(self):
        for token in (
            "dailyActionDataReadiness",
            "dailyActionReadinessAttentionSignal",
            "renderDailyActionRanking",
        ):
            self.assertIn(token, JS)

if __name__ == "__main__":
    unittest.main()
