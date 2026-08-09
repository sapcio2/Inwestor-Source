import unittest
from pathlib import Path

R=Path(__file__).resolve().parents[1]
JS=(R/"app/frontend/composite_decision_details.js").read_text(encoding="utf-8")
CSS=(R/"app/frontend/styles.css").read_text(encoding="utf-8")

class T(unittest.TestCase):
    def test_signal_helpers_exist(self):
        self.assertIn("function dailyActionReadinessAttentionSignal(items)", JS)
        self.assertIn("function renderDailyActionReadinessAttentionSignal(items)", JS)

    def test_three_signal_states_exist(self):
        for token in ('status: "READY"', 'status: "VERIFY"', 'status: "LIMITED"'):
            self.assertIn(token, JS)

    def test_user_labels_exist(self):
        for token in ("OK", "SPRAWDŹ", "OGRANICZONE"):
            self.assertIn(token, JS)

    def test_signal_reuses_readiness(self):
        self.assertIn("const readiness = dailyActionDataReadiness(items);", JS)

    def test_signal_is_rendered_in_header(self):
        self.assertIn("${renderDailyActionReadinessAttentionSignal(items)}", JS)

    def test_styles_exist(self):
        self.assertIn(".daily-action-readiness-signal {", CSS)

if __name__=="__main__":
    unittest.main()
