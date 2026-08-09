import unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
JS=(ROOT/"app/frontend/composite_decision_details.js").read_text(encoding="utf-8")
class T(unittest.TestCase):
    def test_visibility_layer_is_read_only(self):
        a=JS.index("function renderDecisionTimelineAttentionState(summary)")
        b=JS.index("function renderDecisionTimelineTrendAlert", a)
        block=JS[a:b]
        for x in ("fetch(","refreshMarketData","refreshFundamental","createFairValueProposal","recordDecisionRecheck","placeOrder","executeOrder"): self.assertNotIn(x, block)
    def test_existing_fingerprint_and_severity_are_used(self):
        a=JS.index("function renderDecisionTimelineAttentionState(summary)")
        b=JS.index("function renderDecisionTimelineTrendAlert", a)
        block=JS[a:b]
        self.assertIn("decisionTimelineAttentionFingerprint(summary)", block)
        self.assertIn("decisionTimelineTrendSeverity(summary)", block)
    def test_no_decision_rewrite(self):
        a=JS.index("function renderDecisionTimelineAttentionState(summary)")
        b=JS.index("function renderDecisionTimelineTrendAlert", a)
        block=JS[a:b]
        self.assertNotIn("priority_action =", block)
        self.assertNotIn("decision =", block)
if __name__=="__main__": unittest.main()
