import unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
APP=(ROOT/"app/frontend/app.js").read_text(encoding="utf-8")
class T(unittest.TestCase):
    def test_persistence_is_local_only(self):
        a=APP.index("const DECISION_TREND_ACK_STORAGE_KEY")
        b=APP.index("function decisionTrendAcknowledgementKey", a)
        block=APP[a:b]
        self.assertIn("localStorage", block)
        for x in ("fetch(","recordDecisionRecheck(","executeOrder(","placeOrder("): self.assertNotIn(x, block)
    def test_no_decision_rewrite_in_persistence_layer(self):
        a=APP.index("const DECISION_TREND_ACK_STORAGE_KEY")
        b=APP.index("function decisionTrendAcknowledgementKey", a)
        block=APP[a:b]
        self.assertNotIn("priority_action =", block)
        self.assertNotIn("decision =", block)
    def test_attention_state_still_compares_fingerprint(self):
        self.assertIn("acknowledgedFingerprint === fingerprint", APP)
    def test_existing_acknowledgement_flow_remains(self):
        self.assertIn("acknowledgeDecisionTrendAlert", APP)
        self.assertIn("syncDecisionTrendAttentionState", APP)
if __name__=="__main__": unittest.main()
