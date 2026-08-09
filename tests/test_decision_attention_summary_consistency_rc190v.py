import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
JS = (ROOT / "app/frontend/composite_decision_details.js").read_text(encoding="utf-8")
CSS = (ROOT / "app/frontend/styles.css").read_text(encoding="utf-8")

class T(unittest.TestCase):
    def test_compact_signal_is_primary(self):
        self.assertIn('data-attention-role="primary"', JS)
        self.assertIn("Stan decyzji", JS)

    def test_freshness_and_trust_are_secondary(self):
        self.assertIn('decision-ux-signal--secondary" data-signal="freshness"', JS)
        self.assertIn('decision-ux-signal--secondary" data-signal="trust"', JS)

    def test_timeline_alert_is_detail(self):
        self.assertIn('data-attention-role="detail"', JS)
        self.assertIn("Szczegóły trendu", JS)

    def test_old_trend_alert_label_is_removed(self):
        self.assertNotIn("<span>Trend Alert</span>", JS)

    def test_styles_exist(self):
        self.assertIn(".decision-ux-signal--secondary", CSS)
        self.assertIn('.decision-timeline-alert[data-attention-role="detail"]', CSS)

if __name__ == "__main__":
    unittest.main()
