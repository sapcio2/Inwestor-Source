import unittest
from pathlib import Path
R=Path(__file__).resolve().parents[1]
A=(R/"app/frontend/app.js").read_text(encoding="utf-8")
class T(unittest.TestCase):
    def test_no_scroll_workaround_in_save(self):
        s=A.index("function saveDailyActionWorkflowContext(sourceElement)")
        e=A.index("function setDailyActionWorkflowState",s)
        b=A[s:e]
        for x in ("scrollBy","requestAnimationFrame","overflowAnchor","previousPanelTop","loadCompositeDecisionDetails("):
            self.assertNotIn(x,b)
    def test_refresh_dom_only(self):
        s=A.index("function refreshDailyActionWorkflowPlanIndicators(panel)")
        e=A.index("function saveDailyActionWorkflowContext",s)
        b=A[s:e]
        for x in ("fetch(","localStorage","placeOrder(","executeOrder("):
            self.assertNotIn(x,b)
if __name__=="__main__": unittest.main()
