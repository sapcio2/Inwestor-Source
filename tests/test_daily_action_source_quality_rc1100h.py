
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
JS = (ROOT / "app/frontend/composite_decision_details.js").read_text(encoding="utf-8")
CSS = (ROOT / "app/frontend/styles.css").read_text(encoding="utf-8")

class T(unittest.TestCase):
    def test_coverage_helpers_exist(self):
        self.assertIn("function dailyActionHistoryCoverage(history)", JS)
        self.assertIn("function dailyActionSourceQuality(item)", JS)

    def test_three_coverage_levels_exist(self):
        for token in ('level: "FULL"', 'level: "PARTIAL"', 'level: "NONE"'):
            self.assertIn(token, JS)

    def test_source_only_is_distinguished(self):
        self.assertIn('"SOURCE_ONLY"', JS)
        self.assertIn('"DECISION"', JS)
        self.assertIn('"BRAK HISTORII"', JS)

    def test_source_only_is_sorted_after_decision_records(self):
        self.assertIn("qualityOrder", JS)
        self.assertIn("qualityOrder[b.sourceQuality] - qualityOrder[a.sourceQuality]", JS)

    def test_coverage_is_rendered(self):
        self.assertIn('data-history-coverage="${item.coverage.level}"', JS)
        self.assertIn("${item.coverage.label}", JS)

    def test_styles_exist(self):
        self.assertIn(".daily-action-ranking__coverage {", CSS)
        self.assertIn('[data-history-coverage="NONE"]', CSS)

if __name__ == "__main__":
    unittest.main()
