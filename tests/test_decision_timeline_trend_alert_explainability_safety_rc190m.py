import unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
JS=(ROOT/"app/frontend/composite_decision_details.js").read_text(encoding="utf-8")
class T(unittest.TestCase):
    def test_explainability_is_read_only(self):
        a=JS.index("function decisionTimelineTrendAlertExplainability")
        b=JS.index("function renderDecisionTimelineTrendAlert", a)
        block=JS[a:b]
        for x in ("fetch(","refreshMarketData","refreshFundamental","createFairValueProposal","recordDecisionRecheck","placeOrder","executeOrder"): self.assertNotIn(x, block)
    def test_existing_alert_logic_remains(self):
        self.assertIn('if (summary?.confidenceTrend === "SPADA") issues.push("Decision Confidence pogarsza się.");', JS)
        self.assertIn('if (summary?.fairValueTrend === "SPADA") issues.push("Fair Value pogarsza się.");', JS)
        self.assertIn('summary?.stability === "ZMIENNA"', JS)
    def test_no_decision_rewrite(self):
        a=JS.index("function decisionTimelineTrendAlertExplainability")
        b=JS.index("function renderDecisionTimelineTrendAlert", a)
        block=JS[a:b]
        self.assertNotIn("priority_action =", block)
        self.assertNotIn("decision =", block)
if __name__=="__main__": unittest.main()
