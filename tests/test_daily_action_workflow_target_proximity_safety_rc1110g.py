import unittest
from pathlib import Path
R=Path(__file__).resolve().parents[1]
JS=(R/"app/frontend/composite_decision_details.js").read_text(encoding="utf-8")
class T(unittest.TestCase):
    def _block(self):
        a=JS.index("function dailyActionWorkflowTargetProximity(signal)")
        b=JS.index("function dailyActionWorkflowTargetDistanceText(signal)",a)
        return JS[a:b]
    def test_read_only(self):
        block=self._block()
        for f in ("fetch(","localStorage?.setItem","placeOrder(","executeOrder(","recordDecisionRecheck(","refreshMarketData","refreshFundamental"):
            self.assertNotIn(f,block)
    def test_no_decision_mutation(self):
        block=self._block()
        for f in ("priority_action =","decision =","score =","recommendation =",".sort("):
            self.assertNotIn(f,block)
    def test_no_execution_semantics(self):
        block=self._block().lower()
        self.assertNotIn("placeorder",block)
        self.assertNotIn("executeorder",block)
if __name__=="__main__": unittest.main()
