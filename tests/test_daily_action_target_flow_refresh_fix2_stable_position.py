import unittest
from pathlib import Path
R=Path(__file__).resolve().parents[1]; A=(R/"app/frontend/app.js").read_text(encoding="utf-8")
class T(unittest.TestCase):
 def test_local_refresh_replaces_stable_position(self):
  self.assertIn("refreshDailyActionWorkflowPlanIndicators",A)
  self.assertNotIn("function nextAnimationFrame()",A)
if __name__=="__main__": unittest.main()
