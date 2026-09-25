from pathlib import Path
import unittest

class OpmEahFix5ComparisonLabelsTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        root = Path(__file__).resolve().parents[1]
        cls.rc = (root / "app/frontend/report_center.js").read_text(encoding="utf-8")
        cls.pp = (root / "app/frontend/portfolio_performance.js").read_text(encoding="utf-8")

    def test_true_h1_heading_uses_h1_year(self):
        self.assertIn('`H1 ${String(comparison.yoy_period_end).slice(0, 4)}`', self.rc)
        self.assertIn('comparableHalfYear && comparison.yoy_period_end', self.rc)

    def test_true_h1_has_no_quarter_to_quarter_comparison(self):
        self.assertIn('comparableHalfYear ? "—"', self.rc)
        self.assertIn('comparableHalfYear ? "nie dotyczy"', self.rc)

    def test_regular_comparison_labels_remain(self):
        self.assertIn('this.comparisonPeriodLabel(comparison.yoy_period_end)', self.rc)
        self.assertIn('this.comparisonPeriodLabel(comparison.previous_period_end)', self.rc)
        self.assertIn('fmtDate(comparison.yoy_period_end)', self.rc)
        self.assertIn('fmtDate(comparison.previous_period_end)', self.rc)

    def test_fix4_true_h1_presentation_remains(self):
        self.assertIn('"Skumulowane dane H1"', self.rc)
        self.assertIn("Dane skumulowane H1 porównane r/r z H1 poprzedniego roku.", self.rc)
        self.assertIn('statement.half_year_comparable === true', self.rc)

    def test_cache_bust_updated(self):
        self.assertIn('const module = await import("./report_center.js?v=opmeahfix5");', self.pp)
        self.assertNotIn('const module = await import("./report_center.js?v=opmeahfix4");', self.pp)

if __name__ == "__main__":
    unittest.main()
