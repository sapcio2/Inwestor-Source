from pathlib import Path
import unittest

class OpmEahFix4PresentationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        root = Path(__file__).resolve().parents[1]
        cls.report_center = (root / "app/frontend/report_center.js").read_text(encoding="utf-8")
        cls.portfolio = (root / "app/frontend/portfolio_performance.js").read_text(encoding="utf-8")

    def test_true_h1_has_cumulative_label(self):
        self.assertIn('statement.half_year_comparable === true', self.report_center)
        self.assertIn('"Skumulowane dane H1"', self.report_center)

    def test_true_h1_has_h1_yoy_notice(self):
        self.assertIn("Dane skumulowane H1 porównane r/r z H1 poprzedniego roku.", self.report_center)

    def test_fallback_half_year_warning_is_preserved(self):
        self.assertIn('"Dane kwartalne w raporcie półrocznym"', self.report_center)
        self.assertIn("nie są skumulowanymi wynikami H1", self.report_center)

    def test_regular_period_labels_are_preserved(self):
        self.assertIn('statement.period_type === "ANNUAL"', self.report_center)
        self.assertIn('"Kwartalny"', self.report_center)

    def test_cache_bust_is_updated(self):
        self.assertIn('const module = await import("./report_center.js?v=opmeahfix5");', self.portfolio)
        self.assertNotIn('const module = await import("./report_center.js?v=opmeahfix4");', self.portfolio)
        self.assertNotIn('const module = await import("./report_center.js?v=votfix7");', self.portfolio)

if __name__ == "__main__":
    unittest.main()
