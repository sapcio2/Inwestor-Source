import unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
JS=(ROOT/"app/frontend/composite_decision_details.js").read_text(encoding="utf-8")
CSS=(ROOT/"app/frontend/styles.css").read_text(encoding="utf-8")
class T(unittest.TestCase):
    def test_helpers(self):
        self.assertIn("function decisionTimelineTrendAlert(summary)", JS)
        self.assertIn("function renderDecisionTimelineTrendAlert(summary)", JS)
    def test_declines(self):
        self.assertIn('summary?.confidenceTrend === "SPADA"', JS)
        self.assertIn('summary?.fairValueTrend === "SPADA"', JS)
    def test_instability(self):
        self.assertIn('summary?.stability === "ZMIENNA"', JS)
        self.assertIn("Number(summary?.significantChanges || 0) >= 3", JS)
    def test_states(self):
        for x in ('level: "STABLE"', '"WATCH"', '"WARNING"'): self.assertIn(x, JS)
    def test_rendered(self):
        self.assertIn("${renderDecisionTimelineTrendAlert(summary)}", JS)
    def test_styles(self):
        self.assertIn(".decision-timeline-alert {", CSS)
        self.assertIn('[data-alert-level="WATCH"]', CSS)
        self.assertIn('[data-alert-level="WARNING"]', CSS)
if __name__=="__main__": unittest.main()
