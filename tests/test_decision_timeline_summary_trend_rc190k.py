import unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
JS=(ROOT/"app/frontend/composite_decision_details.js").read_text(encoding="utf-8")
CSS=(ROOT/"app/frontend/styles.css").read_text(encoding="utf-8")
class T(unittest.TestCase):
    def test_helpers(self):
        self.assertIn("decisionTimelineTrendSummary", JS)
        self.assertIn("renderDecisionTimelineTrendSummary", JS)
    def test_signals(self):
        for x in ("Stabilność decyzji","Decision Confidence","Fair Value","Istotne zmiany"): self.assertIn(x, JS)
    def test_rendered(self):
        self.assertIn("${renderDecisionTimelineTrendSummary(history)}", JS)
    def test_styles(self):
        self.assertIn(".decision-timeline-summary", CSS)
if __name__=="__main__": unittest.main()
