import unittest
from pathlib import Path
R=Path(__file__).resolve().parents[1]
JS=(R/"app/frontend/composite_decision_details.js").read_text(encoding="utf-8")
CSS=(R/"app/frontend/styles.css").read_text(encoding="utf-8")
class T(unittest.TestCase):
    def test_helper(self):
        self.assertIn("function dailyActionWorkflowTargetProximity(signal)",JS)
    def test_levels(self):
        for x in ("NONE","UNKNOWN","FAR","NEAR","CLOSE","VERY_CLOSE","AT_TARGET"):
            self.assertIn(f'"{x}"',JS)
    def test_thresholds(self):
        for x in ("pct <= 5","pct <= 2","pct <= 1"):
            self.assertIn(x,JS)
    def test_renderer(self):
        self.assertIn("function renderDailyActionWorkflowTargetProximity(signal)",JS)
        self.assertIn("data-workflow-target-proximity",JS)
        self.assertIn("${renderDailyActionWorkflowTargetProximity(targetDistance)}",JS)
    def test_styles(self):
        self.assertIn(".daily-action-workflow-proximity {",CSS)
        self.assertIn('[data-proximity-level="VERY_CLOSE"]',CSS)
if __name__=="__main__": unittest.main()
