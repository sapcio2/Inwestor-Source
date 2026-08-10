import unittest
from pathlib import Path
R=Path(__file__).resolve().parents[1]
DETAILS=(R/"app/frontend/composite_decision_details.js").read_text(encoding="utf-8")
APP=(R/"app/frontend/app.js").read_text(encoding="utf-8")
CSS=(R/"app/frontend/styles.css").read_text(encoding="utf-8")
class T(unittest.TestCase):
    def test_buttons(self):
        for x in ("WATCHING","WAIT_PRICE","PLANNING","SKIP"):
            self.assertIn(f'data-set-daily-action-workflow="{x}"', DETAILS)
    def test_setter(self):
        self.assertIn("function setDailyActionWorkflowState(value, sourceElement = null)", APP)
        self.assertIn("panel.dataset.workflowState = normalized;", APP)
    def test_click_delegation(self):
        self.assertIn("[data-set-daily-action-workflow]", APP)
        self.assertIn("setDailyActionWorkflowState(", APP)
    def test_styles(self):
        self.assertIn(".daily-action-workflow-foundation__states > button {", CSS)
if __name__=="__main__": unittest.main()
