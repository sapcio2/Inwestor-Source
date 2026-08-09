import unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
JS=(ROOT/"app/frontend/composite_decision_details.js").read_text(encoding="utf-8")
CSS=(ROOT/"app/frontend/styles.css").read_text(encoding="utf-8")
class T(unittest.TestCase):
    def test_explainability_helpers_exist(self):
        self.assertIn("function decisionTimelineTrendAlertExplainability(summary)", JS)
        self.assertIn("function renderDecisionTimelineTrendAlertExplainability(summary)", JS)
    def test_four_reason_codes_exist(self):
        for x in ("CONFIDENCE_DOWN","FAIR_VALUE_DOWN","DECISION_UNSTABLE","MANY_SIGNIFICANT_CHANGES"): self.assertIn(x, JS)
    def test_human_readable_reason_labels_exist(self):
        for x in ("Decision Confidence spada","Fair Value spada","Decyzja jest niestabilna","Wiele istotnych zmian"): self.assertIn(x, JS)
    def test_alert_renders_explainability(self):
        self.assertIn("${renderDecisionTimelineTrendAlertExplainability(summary)}", JS)
        self.assertIn("Dlaczego pojawił się alert?", JS)
    def test_stable_state_is_explained(self):
        self.assertIn("Brak aktywnych czynników ostrzegawczych.", JS)
    def test_styles_exist(self):
        self.assertIn(".decision-timeline-alert__explainability {", CSS)
        self.assertIn(".decision-timeline-alert__explainability--stable", CSS)
if __name__=="__main__": unittest.main()
