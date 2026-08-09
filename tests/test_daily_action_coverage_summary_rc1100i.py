
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
JS = (ROOT / "app/frontend/composite_decision_details.js").read_text(encoding="utf-8")
CSS = (ROOT / "app/frontend/styles.css").read_text(encoding="utf-8")

class T(unittest.TestCase):
    def test_summary_helpers_exist(self):
        self.assertIn("function dailyActionCoverageSummary(items)", JS)
        self.assertIn("function renderDailyActionCoverageSummary(items)", JS)

    def test_summary_counts_three_levels(self):
        for token in ("full", "partial", "none"):
            self.assertIn(token, JS)

    def test_coverage_ratio_and_percent_exist(self):
        self.assertIn("coverageRatio", JS)
        self.assertIn("coveragePct", JS)
        self.assertIn("Math.round(coverageRatio * 100)", JS)

    def test_summary_is_rendered_in_ranking(self):
        self.assertIn("${renderDailyActionCoverageSummary(items)}", JS)

    def test_user_facing_labels_exist(self):
        for token in ("Pokrycie danych", "Pełna historia", "Częściowa", "Brak historii"):
            self.assertIn(token, JS)

    def test_styles_exist(self):
        self.assertIn(".daily-action-coverage-summary {", CSS)
        self.assertIn("[data-coverage-level=\"NONE\"]", CSS)

if __name__ == "__main__":
    unittest.main()
