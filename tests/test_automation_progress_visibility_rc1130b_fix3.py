from __future__ import annotations

from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]


class AutomationProgressVisibilityRC1130bFix3Tests(unittest.TestCase):
    def test_hidden_progress_is_force_hidden_in_css(self):
        css = (ROOT / "app/frontend/styles.css").read_text(encoding="utf-8")
        self.assertIn(".automation-progress[hidden]", css)
        self.assertIn("display: none", css)

    def test_automation_view_toggles_hidden_attribute(self):
        view = (ROOT / "app/frontend/automation.js").read_text(encoding="utf-8")
        self.assertIn("progress.hidden = !this.busy", view)


if __name__ == "__main__":
    unittest.main()
