import unittest
from pathlib import Path

R=Path(__file__).resolve().parents[1]
JS=(R/"app/frontend/composite_decision_details.js").read_text(encoding="utf-8")

class T(unittest.TestCase):
    def test_readiness_is_read_only(self):
        a=JS.index("function dailyActionDataReadiness(items)")
        b=JS.index('function renderDailyActionRanking(items, limit = 5, activeSymbol = "")', a)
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

    def test_readiness_does_not_change_ranking_or_decision(self):
        a=JS.index("function dailyActionDataReadiness(items)")
        b=JS.index('function renderDailyActionRanking(items, limit = 5, activeSymbol = "")', a)
        block=JS[a:b]
        self.assertNotIn(".sort(", block)
        self.assertNotIn("priority_action =", block)
        self.assertNotIn("decision =", block)

    def test_previous_guidance_contract_remains(self):
        for token in (
            "dailyActionCoverageGuidance",
            "SPRAWDŹ INSTRUMENT",
            "ZWERYFIKUJ HISTORIĘ",
            "data-open-missing-coverage-instrument",
        ):
            self.assertIn(token, JS)

if __name__=="__main__":
    unittest.main()
