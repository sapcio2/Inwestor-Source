import unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
JS=(ROOT/"app/frontend/composite_decision_details.js").read_text(encoding="utf-8")
APP=(ROOT/"app/frontend/app.js").read_text(encoding="utf-8")
CSS=(ROOT/"app/frontend/styles.css").read_text(encoding="utf-8")
class T(unittest.TestCase):
    def test_attention_helpers_exist(self):
        for x in ("decisionTimelineAttentionFingerprint","decisionTimelineAttentionState","renderDecisionTimelineAttentionState"): self.assertIn(x, JS)
    def test_new_and_acknowledged_states_exist(self):
        for x in ('status: acknowledged ? "ACKNOWLEDGED" : "NEW"', "ALERT PRZEJRZANY", "WYMAGA UWAGI"): self.assertIn(x, JS)
    def test_acknowledge_button_is_rendered(self):
        self.assertIn("data-acknowledge-decision-trend", JS)
        self.assertIn("Oznacz jako przejrzany", JS)
    def test_frontend_store_and_sync_exist(self):
        for x in ("decisionTrendAcknowledgements","syncDecisionTrendAttentionState","acknowledgeDecisionTrendAlert"): self.assertIn(x, APP)
    def test_fingerprint_depends_on_severity_and_reasons(self):
        self.assertIn("decisionTimelineTrendSeverity(summary)", JS)
        self.assertIn("decisionTimelineTrendAlertExplainability(summary)", JS)
    def test_styles_exist(self):
        self.assertIn(".decision-timeline-attention {", CSS)
        self.assertIn('[data-attention-state="NEW"]', CSS)
        self.assertIn('[data-attention-state="ACKNOWLEDGED"]', CSS)
if __name__=="__main__": unittest.main()
