import unittest
from pathlib import Path

R=Path(__file__).resolve().parents[1]
JS=(R/"app/frontend/composite_decision_details.js").read_text(encoding="utf-8")
CSS=(R/"app/frontend/styles.css").read_text(encoding="utf-8")

class T(unittest.TestCase):
    def test_readiness_helpers_exist(self):
        self.assertIn("function dailyActionDataReadiness(items)", JS)
        self.assertIn("function renderDailyActionDataReadiness(items)", JS)

    def test_three_readiness_states_exist(self):
        for token in ('status: "READY"', 'status: "VERIFY"', 'status: "LIMITED"'):
            self.assertIn(token, JS)

    def test_user_labels_exist(self):
        for token in ("GOTOWE", "WYMAGA WERYFIKACJI", "OGRANICZONE DANE", "Gotowość danych"):
            self.assertIn(token, JS)

    def test_readiness_uses_coverage_and_trust(self):
        self.assertIn("dailyActionCoverageSummary(items)", JS)
        self.assertIn("dailyActionCoverageTrustLevel(summary)", JS)

    def test_readiness_is_rendered_in_ranking(self):
        self.assertIn("${renderDailyActionDataReadiness(items)}", JS)

    def test_styles_exist(self):
        self.assertIn(".daily-action-readiness {", CSS)
        for status in ("READY", "VERIFY", "LIMITED"):
            self.assertIn(f'[data-readiness-status="{status}"]', CSS)

if __name__=="__main__":
    unittest.main()
