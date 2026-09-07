from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]


class ReportCenterRC14bTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.js = (ROOT / "app/frontend/report_center.js").read_text()
        cls.css = (ROOT / "app/frontend/styles.css").read_text()

    def test_financial_statement_renders_assessment_before_raw_results(self):
        self.assertIn("const assessment = statement.assessment || null;", self.js)
        self.assertIn("${this.renderFinancialAssessment(assessment)}<section", self.js)

    def test_assessment_card_shows_score_rating_and_coverage(self):
        self.assertIn("Automatyczna ocena raportu", self.js)
        self.assertIn("/ 10", self.js)
        self.assertIn("Kompletność danych:", self.js)
        self.assertIn("assessment.coverage_pct", self.js)
        self.assertIn("assessment.rating", self.js)

    def test_assessment_card_shows_strengths_and_weaknesses(self):
        self.assertIn('"Mocne strony"', self.js)
        self.assertIn('"Słabe strony"', self.js)
        self.assertIn("assessment.strengths", self.js)
        self.assertIn("assessment.weaknesses", self.js)

    def test_missing_assessment_is_safe(self):
        self.assertIn('if (!assessment || typeof assessment !== "object") return "";', self.js)

    def test_no_prediction_language_is_added(self):
        lower = self.js.lower()
        self.assertNotIn("przewidywany termin raportu", lower)
        self.assertNotIn("szacowany termin raportu", lower)
        self.assertNotIn("estimated report date", lower)

    def test_styles_exist_and_are_responsive(self):
        self.assertIn("RC1.4b — automatic report assessment Web UI", self.css)
        self.assertIn(".report-center-assessment-card", self.css)
        self.assertIn(".report-center-assessment-lists", self.css)
        self.assertIn("@media (max-width: 800px)", self.css)


if __name__ == "__main__":
    unittest.main()
