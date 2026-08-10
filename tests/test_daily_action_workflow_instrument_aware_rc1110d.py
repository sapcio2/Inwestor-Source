import unittest
from pathlib import Path
R=Path(__file__).resolve().parents[1]
D=(R/"app/frontend/composite_decision_details.js").read_text(encoding="utf-8")
A=(R/"app/frontend/app.js").read_text(encoding="utf-8")
class T(unittest.TestCase):
    def test_v2_key(self):
        self.assertIn("inwestor.dailyActionWorkflowStateBySymbol.v2", D)
    def test_symbol_helpers(self):
        for x in ("dailyActionWorkflowSymbol","dailyActionWorkflowStateMap","dailyActionWorkflowStoredStateForSymbol"):
            self.assertIn(x,D)
    def test_renderer_items(self):
        self.assertIn("function renderDailyActionWorkflowFoundation(items = [])",D)
        self.assertIn('data-workflow-symbol="${symbol}"',D)
        self.assertIn("${renderDailyActionWorkflowFoundation(items)}",D)
    def test_persist_symbol(self):
        self.assertIn('function persistDailyActionWorkflowState(value, symbol = "")',A)
        self.assertIn('panel.dataset.workflowSymbol || ""',A)
if __name__=="__main__": unittest.main()
