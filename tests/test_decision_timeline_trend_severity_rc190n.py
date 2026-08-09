import unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
JS=(ROOT/"app/frontend/composite_decision_details.js").read_text(encoding="utf-8")
CSS=(ROOT/"app/frontend/styles.css").read_text(encoding="utf-8")
class T(unittest.TestCase):
    def test_severity_helpers_exist(self):
        self.assertIn("function decisionTimelineTrendSeverity(summary)", JS)
        self.assertIn("function renderDecisionTimelineTrendSeverity(summary)", JS)
    def test_levels_exist(self):
        for x in ('level: "INFO"', 'level: "WATCH"', 'level: "WARNING"'): self.assertIn(x, JS)
    def test_priority_values_exist(self):
        for x in ("priority: 1","priority: 2","priority: 3"): self.assertIn(x, JS)
    def test_severity_uses_existing_signals(self):
        for x in ("confidenceTrend","fairValueTrend","stability","significantChanges"): self.assertIn(x, JS)
    def test_severity_is_rendered_inside_alert(self):
        self.assertIn("${renderDecisionTimelineTrendSeverity(summary)}", JS)
    def test_styles_exist(self):
        self.assertIn(".decision-timeline-severity {", CSS)
        for x in ('[data-severity="INFO"]', '[data-severity="WATCH"]', '[data-severity="WARNING"]'): self.assertIn(x, CSS)
if __name__=="__main__": unittest.main()
