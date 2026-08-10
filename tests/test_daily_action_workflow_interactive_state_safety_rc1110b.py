import unittest
from pathlib import Path
R=Path(__file__).resolve().parents[1]
APP=(R/"app/frontend/app.js").read_text(encoding="utf-8")
DETAILS=(R/"app/frontend/composite_decision_details.js").read_text(encoding="utf-8")
class T(unittest.TestCase):
    def test_frontend_only(self):
        a=APP.index("function setDailyActionWorkflowState")
        b=APP.index('document.addEventListener("click"',a)
        block=APP[a:b]
        for f in ("fetch(","localStorage","sessionStorage","placeOrder(","executeOrder(","recordDecisionRecheck(","refreshMarketData","refreshFundamental"):
            self.assertNotIn(f,block)
    def test_no_decision_mutation(self):
        a=APP.index("function setDailyActionWorkflowState")
        b=APP.index('document.addEventListener("click"',a)
        block=APP[a:b]
        for f in ("priority_action =","decision =","score =","recommendation ="):
            self.assertNotIn(f,block)
    def test_previous_foundation(self):
        for x in ("dailyActionWorkflowFoundationState","dailyActionWorkflowFoundationMeta","renderDailyActionWorkflowFoundation"):
            self.assertIn(x,DETAILS)
if __name__=="__main__": unittest.main()
