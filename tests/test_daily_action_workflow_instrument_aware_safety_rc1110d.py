import unittest
from pathlib import Path
R=Path(__file__).resolve().parents[1]
A=(R/"app/frontend/app.js").read_text(encoding="utf-8")
D=(R/"app/frontend/composite_decision_details.js").read_text(encoding="utf-8")
class T(unittest.TestCase):
    def test_no_backend_trading(self):
        a=A.index("function persistDailyActionWorkflowState")
        b=A.index('document.addEventListener("click"',a)
        block=A[a:b]
        for f in ("fetch(","placeOrder(","executeOrder(","recordDecisionRecheck(","refreshMarketData","refreshFundamental"):
            self.assertNotIn(f,block)
    def test_no_decision_mutation(self):
        a=A.index("function persistDailyActionWorkflowState")
        b=A.index('document.addEventListener("click"',a)
        block=A[a:b]
        for f in ("priority_action =","decision =","score =","recommendation ="):
            self.assertNotIn(f,block)
    def test_v1_fallback(self):
        self.assertIn("return dailyActionWorkflowStoredState();",D)
if __name__=="__main__": unittest.main()
