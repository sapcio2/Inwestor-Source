import unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
APP=(ROOT/"app/frontend/app.js").read_text(encoding="utf-8")
CSS=(ROOT/"app/frontend/styles.css").read_text(encoding="utf-8")
class T(unittest.TestCase):
    def test_storage_key_exists(self):
        self.assertIn("DECISION_TREND_ACK_STORAGE_KEY", APP)
        self.assertIn("inwestor.decisionTrendAcknowledgements.v1", APP)
    def test_load_and_persist_helpers_exist(self):
        self.assertIn("function loadDecisionTrendAcknowledgements()", APP)
        self.assertIn("function persistDecisionTrendAcknowledgements()", APP)
    def test_store_is_loaded_from_persistence(self):
        self.assertIn("const decisionTrendAcknowledgements = loadDecisionTrendAcknowledgements();", APP)
    def test_acknowledge_persists_after_set(self):
        set_pos=APP.index("decisionTrendAcknowledgements.set(")
        persist_pos=APP.index("persistDecisionTrendAcknowledgements();", set_pos)
        sync_pos=APP.index("syncDecisionTrendAttentionState(root);", persist_pos)
        self.assertLess(set_pos, persist_pos)
        self.assertLess(persist_pos, sync_pos)
    def test_local_storage_failures_are_non_fatal(self):
        self.assertGreaterEqual(APP.count("catch (_error)"), 2)
    def test_acknowledged_style_marks_saved_state(self):
        self.assertIn("zapisano", CSS)
if __name__=="__main__": unittest.main()
