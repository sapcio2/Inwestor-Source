import unittest
from pathlib import Path

R=Path(__file__).resolve().parents[1]
APP=(R/"app/frontend/app.js").read_text(encoding="utf-8")

class T(unittest.TestCase):
    def test_guidance_is_ui_only(self):
        a=APP.index("function readinessFocusGuidanceForTarget(target)")
        b=APP.index("document.addEventListener", a)
        block=APP[a:b]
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
        a=APP.index("function readinessFocusGuidanceForTarget(target)")
        b=APP.index("document.addEventListener", a)
        block=APP[a:b]
        self.assertNotIn("priority_action =", block)
        self.assertNotIn("decision =", block)

    def test_previous_focus_contract_remains(self):
        for token in (
            "resolveDailyActionReadinessFocusTarget",
            "focusDailyActionReadiness",
            "[data-gap-level=\"NONE\"]",
            "[data-gap-level=\"PARTIAL\"]",
        ):
            self.assertIn(token, APP)

if __name__=="__main__":
    unittest.main()
