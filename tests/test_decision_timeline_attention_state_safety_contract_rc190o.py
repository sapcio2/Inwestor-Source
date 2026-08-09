import unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
JS=(ROOT/"app/frontend/composite_decision_details.js").read_text(encoding="utf-8")
APP=(ROOT/"app/frontend/app.js").read_text(encoding="utf-8")
class T(unittest.TestCase):
    def test_attention_helpers_are_read_only(self):
        a=JS.index("function decisionTimelineAttentionFingerprint")
        b=JS.index("function renderDecisionTimelineTrendAlert", a)
        block=JS[a:b]
        for x in ("fetch(","refreshMarketData","refreshFundamental","createFairValueProposal","recordDecisionRecheck","placeOrder","executeOrder"): self.assertNotIn(x, block)
    def test_acknowledgement_does_not_call_backend_or_trade(self):
        a=APP.index("const decisionTrendAcknowledgements")
        block=APP[a:]
        for x in ("recordDecisionRecheck(","executeOrder(","placeOrder("): self.assertNotIn(x, block)
    def test_acknowledgement_does_not_rewrite_decision(self):
        a=APP.index("const decisionTrendAcknowledgements")
        block=APP[a:]
        self.assertNotIn("priority_action =", block)
        self.assertNotIn("decision =", block)
    def test_existing_alert_layers_remain(self):
        for x in ("decisionTimelineTrendSeverity","decisionTimelineTrendAlert","decisionTimelineTrendAlertExplainability"): self.assertIn(x, JS)
if __name__=="__main__": unittest.main()
