import unittest
from pathlib import Path
R=Path(__file__).resolve().parents[1]; A=(R/"app/frontend/app.js").read_text(encoding="utf-8")
class T(unittest.TestCase):
 def test_fix4_supersedes_scroll_restore(self): self.assertIn("refreshDailyActionWorkflowPlanIndicators",A)
if __name__=="__main__": unittest.main()
