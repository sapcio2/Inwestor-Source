import unittest
from pathlib import Path
R=Path(__file__).resolve().parents[1]
A=(R/"app/frontend/app.js").read_text(encoding="utf-8")
D=(R/"app/frontend/composite_decision_details.js").read_text(encoding="utf-8")
class T(unittest.TestCase):
    def test_current_price_data_attr(self):
        self.assertIn('data-workflow-current-price="${targetDistance.marketPrice ?? ""}"',D)
    def test_local_refresh_exists(self):
        self.assertIn("function refreshDailyActionWorkflowPlanIndicators(panel)",A)
    def test_save_no_full_reload(self):
        s=A.index("function saveDailyActionWorkflowContext(sourceElement)")
        e=A.index("function setDailyActionWorkflowState",s)
        b=A[s:e]
        self.assertIn("refreshDailyActionWorkflowPlanIndicators(panel);",b)
        self.assertNotIn("loadCompositeDecisionDetails(",b)
    def test_no_async_save(self):
        self.assertNotIn("async function saveDailyActionWorkflowContext(sourceElement)",A)
if __name__=="__main__": unittest.main()
