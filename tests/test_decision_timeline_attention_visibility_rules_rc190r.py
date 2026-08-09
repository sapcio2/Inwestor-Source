import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
JS = (ROOT / "app/frontend/composite_decision_details.js").read_text(encoding="utf-8")
CSS = (ROOT / "app/frontend/styles.css").read_text(encoding="utf-8")


class T(unittest.TestCase):
    def test_info_renders_stable_state(self):
        self.assertIn('if (severity.level === "INFO")', JS)
        self.assertIn('data-attention-state="STABLE"', JS)
        self.assertIn("TREND STABILNY", JS)

    def test_stable_state_has_no_ack_button(self):
        start = JS.index('if (severity.level === "INFO")')
        end = JS.index('data-attention-state="NEW"', start)
        stable_block = JS[start:end]
        self.assertNotIn("data-acknowledge-decision-trend", stable_block)

    def test_active_state_keeps_new_and_severity(self):
        self.assertIn('data-attention-state="NEW"', JS)
        self.assertIn('data-attention-severity="${severity.level}"', JS)

    def test_watch_warning_styles_exist(self):
        self.assertIn('[data-attention-severity="WATCH"]', CSS)
        self.assertIn('[data-attention-severity="WARNING"]', CSS)

    def test_acknowledged_is_visually_quieter(self):
        self.assertIn('[data-attention-state="ACKNOWLEDGED"]', CSS)
        self.assertIn("opacity:.68", CSS)

    def test_stable_style_exists(self):
        self.assertIn(".decision-timeline-attention--stable", CSS)


if __name__ == "__main__":
    unittest.main()
