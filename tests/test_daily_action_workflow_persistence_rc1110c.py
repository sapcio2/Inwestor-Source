import unittest
from pathlib import Path
R=Path(__file__).resolve().parents[1]
D=(R/"app/frontend/composite_decision_details.js").read_text(encoding="utf-8")
A=(R/"app/frontend/app.js").read_text(encoding="utf-8")
class T(unittest.TestCase):
    def test_storage_key(self):
        self.assertIn('DAILY_ACTION_WORKFLOW_STORAGE_KEY = "inwestor.dailyActionWorkflowState.v1"', D)
    def test_read_helper(self):
        self.assertIn("function dailyActionWorkflowStoredState()", D)
        self.assertIn("localStorage?.getItem", D)
    def test_renderer_restores(self):
        self.assertIn("dailyActionWorkflowFoundationMeta(dailyActionWorkflowStoredState())", D)
    def test_persist_helper(self):
        self.assertIn("function persistDailyActionWorkflowState(value)", A)
        self.assertIn("localStorage?.setItem", A)
    def test_setter_persists(self):
        self.assertIn("persistDailyActionWorkflowState(normalized);", A)
    def test_panel_marker(self):
        self.assertIn("data-workflow-persisted", D)
if __name__=="__main__": unittest.main()
