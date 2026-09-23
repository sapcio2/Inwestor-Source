from pathlib import Path
import unittest


class VotFix7HalfYearPresentationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.path = Path(__file__).resolve().parents[1] / "app/frontend/report_center.js"
        cls.text = cls.path.read_text(encoding="utf-8")

    def test_half_year_uses_explicit_presentation_label(self):
        self.assertIn('"Dane kwartalne w raporcie półrocznym"', self.text)
        self.assertIn('statement.report_period_semantics || statement.period_type', self.text)

    def test_half_year_warns_values_are_not_cumulative_h1(self):
        self.assertIn("nie są skumulowanymi wynikami H1", self.text)
        self.assertIn("${halfYearNotice}", self.text)

    def test_regular_quarterly_and_annual_labels_are_preserved(self):
        self.assertIn('statement.period_type === "ANNUAL"', self.text)
        self.assertIn('"Kwartalny"', self.text)


if __name__ == "__main__":
    unittest.main()
