import unittest
from pathlib import Path

R=Path(__file__).resolve().parents[1]
APP=(R/"app/frontend/app.js").read_text(encoding="utf-8")
DETAILS=(R/"app/frontend/composite_decision_details.js").read_text(encoding="utf-8")

class T(unittest.TestCase):
    def test_navigation_is_ui_only(self):
        a=APP.index("function focusDailyActionReadiness")
        b=APP.index("document.addEventListener", a)
        block=APP[a:b]
        for forbidden in ("fetch(", "recordDecisionRecheck(", "refreshMarketData", "refreshFundamental", "placeOrder(", "executeOrder("):
            self.assertNotIn(forbidden, block)

    def test_navigation_does_not_rewrite_decisions(self):
        a=APP.index("function focusDailyActionReadiness")
        b=APP.index("document.addEventListener", a)
        block=APP[a:b]
        self.assertNotIn("priority_action =", block)
        self.assertNotIn("decision =", block)

    def test_previous_signal_contract_remains(self):
        for token in ("dailyActionReadinessAttentionSignal", "OK", "SPRAWDŹ", "OGRANICZONE"):
            self.assertIn(token, DETAILS)

if __name__=="__main__":
    unittest.main()
