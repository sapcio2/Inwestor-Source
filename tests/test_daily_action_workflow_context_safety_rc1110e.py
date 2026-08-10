import unittest
from pathlib import Path
R=Path(__file__).resolve().parents[1]
A=(R/"app/frontend/app.js").read_text(encoding="utf-8")
D=(R/"app/frontend/composite_decision_details.js").read_text(encoding="utf-8")
class T(unittest.TestCase):
    def _block(self):
        x=A.index("function persistDailyActionWorkflowContext(symbol, reason, targetPrice)")
        y=A.index("function setDailyActionWorkflowState",x)
        return A[x:y]
    def test_frontend_only(self):
        b=self._block()
        for f in ("fetch(","placeOrder(","executeOrder(","recordDecisionRecheck(","refreshMarketData","refreshFundamental"):
            self.assertNotIn(f,b)
    def test_no_decision_mutation(self):
        b=self._block()
        for f in ("priority_action =","decision =","score =","recommendation =",".sort("):
            self.assertNotIn(f,b)
    def test_reason_bounded(self):
        self.assertIn(".slice(0, 240)",A)
        self.assertIn('maxlength="240"',D)
if __name__=="__main__": unittest.main()
