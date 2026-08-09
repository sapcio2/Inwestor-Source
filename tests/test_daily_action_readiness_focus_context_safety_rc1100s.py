import unittest
from pathlib import Path
R=Path(__file__).resolve().parents[1]
APP=(R/"app/frontend/app.js").read_text(encoding="utf-8")
class T(unittest.TestCase):
    def test_ui_only(self):
        a=APP.index("function resolveDailyActionReadinessFocusTarget()")
        b=APP.index('document.addEventListener("click"', a)
        block=APP[a:b]
        for f in ("fetch(","recordDecisionRecheck(","refreshMarketData","refreshFundamental","placeOrder(","executeOrder("):
            self.assertNotIn(f, block)
    def test_no_rewrite(self):
        a=APP.index("function resolveDailyActionReadinessFocusTarget()")
        b=APP.index('document.addEventListener("click"', a)
        block=APP[a:b]
        self.assertNotIn("priority_action =", block)
        self.assertNotIn("decision =", block)
    def test_previous_navigation(self):
        self.assertIn("function focusDailyActionReadiness", APP)
        self.assertIn("[data-open-daily-action-readiness]", APP)
if __name__=="__main__":
    unittest.main()
