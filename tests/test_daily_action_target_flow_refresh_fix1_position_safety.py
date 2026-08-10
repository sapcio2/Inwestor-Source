import unittest
from pathlib import Path
R=Path(__file__).resolve().parents[1]; A=(R/"app/frontend/app.js").read_text(encoding="utf-8")
class T(unittest.TestCase):
 def test_no_scroll_workaround(self):
  self.assertNotIn("restoreDailyActionWorkflowViewportPositionStable",A)
if __name__=="__main__": unittest.main()
