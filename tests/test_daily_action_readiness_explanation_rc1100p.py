import unittest
from pathlib import Path

R=Path(__file__).resolve().parents[1]
JS=(R/"app/frontend/composite_decision_details.js").read_text(encoding="utf-8")
CSS=(R/"app/frontend/styles.css").read_text(encoding="utf-8")

class T(unittest.TestCase):
    def test_helpers_exist(self):
        self.assertIn("function dailyActionReadinessExplanation(items)", JS)
        self.assertIn("function renderDailyActionReadinessExplanation(items)", JS)

    def test_explanation_uses_existing_summary_and_readiness(self):
        self.assertIn("dailyActionCoverageSummary(items)", JS)
        self.assertIn("dailyActionDataReadiness(items)", JS)

    def test_counts_are_exposed(self):
        for token in ("full: summary.full", "partial: summary.partial", "none: summary.none", "total: summary.total"):
            self.assertIn(token, JS)

    def test_limiting_factor_exists(self):
        self.assertIn("instrumentów nie ma historii decyzji.", JS)
        self.assertIn("instrumentów ma tylko częściową historię.", JS)

    def test_explanation_is_rendered(self):
        self.assertIn("${renderDailyActionReadinessExplanation(items)}", JS)
        self.assertIn("Dlaczego?", JS)

    def test_styles_exist(self):
        self.assertIn(".daily-action-readiness-explanation {", CSS)

if __name__=="__main__":
    unittest.main()
