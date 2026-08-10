import unittest
from pathlib import Path
R=Path(__file__).resolve().parents[1]
JS=(R/"app/frontend/composite_decision_details.js").read_text(encoding="utf-8")
class T(unittest.TestCase):
    def _block(self):
        a=JS.index("function dailyActionWorkflowAttentionSummary(items)")
        b=JS.index("function dailyActionWorkflowTargetDistanceText(signal)",a)
        return JS[a:b]
    def test_read_only(self):
        b=self._block()
        for f in ("fetch(","localStorage?.setItem","placeOrder(","executeOrder(","recordDecisionRecheck(","refreshMarketData","refreshFundamental"):
            self.assertNotIn(f,b)
    def test_no_ranking_mutation(self):
        b=self._block()
        for f in ("priority_action =","decision =","score =","recommendation =",".sort("):
            self.assertNotIn(f,b)
    def test_missing_price_not_attention(self):
        b=self._block()
        self.assertIn('if (proximity.level === "UNKNOWN")',b)
        part=b.split('if (proximity.level === "UNKNOWN")',1)[1].split("continue;",1)[0]
        self.assertIn("summary.missingMarketPrice += 1;",part)
        self.assertNotIn("summary.attention += 1;",part)
if __name__=="__main__": unittest.main()
