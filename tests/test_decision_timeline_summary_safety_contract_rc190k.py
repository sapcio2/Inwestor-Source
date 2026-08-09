import unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
JS=(ROOT/"app/frontend/composite_decision_details.js").read_text(encoding="utf-8")
class T(unittest.TestCase):
    def test_read_only(self):
        a=JS.index("function decisionTimelineTrendSummary")
        b=JS.index("function renderUnifiedDecisionTimeline", a)
        block=JS[a:b]
        for x in ("fetch(","refreshMarketData","refreshFundamental","createFairValueProposal","placeOrder","executeOrder"): self.assertNotIn(x, block)
    def test_filters_preserved(self):
        for x in ("Wszystko","Snapshoty","Rechecki","Istotne zmiany"): self.assertIn(x, JS)
    def test_unified_timeline_preserved(self):
        self.assertIn("renderUnifiedDecisionTimeline(history)", JS)
        self.assertIn("data-unified-decision-history", JS)
if __name__=="__main__": unittest.main()
