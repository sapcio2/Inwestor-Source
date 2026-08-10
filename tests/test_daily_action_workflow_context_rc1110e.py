import unittest
from pathlib import Path
R=Path(__file__).resolve().parents[1]
D=(R/"app/frontend/composite_decision_details.js").read_text(encoding="utf-8")
A=(R/"app/frontend/app.js").read_text(encoding="utf-8")
C=(R/"app/frontend/styles.css").read_text(encoding="utf-8")
class T(unittest.TestCase):
    def test_storage_contract(self):
        self.assertIn("inwestor.dailyActionWorkflowContextBySymbol.v1",D)
        self.assertIn("function dailyActionWorkflowContextForSymbol(symbol)",D)
    def test_fields(self):
        for x in ("data-workflow-target-price","data-workflow-reason","data-save-daily-action-workflow-context"):
            self.assertIn(x,D)
    def test_save_helpers(self):
        self.assertIn("function persistDailyActionWorkflowContext(symbol, reason, targetPrice)",A)
        self.assertIn("function saveDailyActionWorkflowContext(sourceElement)",A)
        self.assertIn("saveDailyActionWorkflowContext(contextSaveButton);",A)
    def test_escape(self):
        self.assertIn("function dailyActionWorkflowEscapeAttribute(value)",D)
        self.assertIn("dailyActionWorkflowEscapeAttribute(context.reason)",D)
        self.assertIn("dailyActionWorkflowEscapeAttribute(context.targetPrice)",D)
    def test_styles(self):
        self.assertIn(".daily-action-workflow-context {",C)
        self.assertIn(".daily-action-workflow-context__save",C)
if __name__=="__main__": unittest.main()
