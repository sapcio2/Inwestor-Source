import unittest
from pathlib import Path

R=Path(__file__).resolve().parents[1]
JS=(R/"app/frontend/composite_decision_details.js").read_text(encoding="utf-8")

class T(unittest.TestCase):
    def test_guidance_is_read_only(self):
        a=JS.index("function dailyActionCoverageGuidance(item)")
        b=JS.index("function renderDailyActionMissingCoverageDiagnostics(items)", a)
        block=JS[a:b]
        for forbidden in (
            "fetch(",
            "recordDecisionRecheck(",
            "refreshMarketData",
            "refreshFundamental",
            "placeOrder(",
            "executeOrder(",
        ):
            self.assertNotIn(forbidden, block)

    def test_guidance_does_not_rewrite_decisions(self):
        a=JS.index("function dailyActionCoverageGuidance(item)")
        b=JS.index("function renderDailyActionMissingCoverageDiagnostics(items)", a)
        block=JS[a:b]
        self.assertNotIn("priority_action =", block)
        self.assertNotIn("decision =", block)

    def test_guidance_does_not_change_ranking_order(self):
        a=JS.index("function dailyActionCoverageGuidance(item)")
        b=JS.index("function renderDailyActionMissingCoverageDiagnostics(items)", a)
        block=JS[a:b]
        self.assertNotIn(".sort(", block)

    def test_previous_navigation_contract_remains(self):
        for token in (
            "data-open-missing-coverage-instrument",
            "dailyActionMissingCoverageDiagnostics",
            "Braki danych",
        ):
            self.assertIn(token, JS)

if __name__=="__main__":
    unittest.main()
