from __future__ import annotations

from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]


class StartupAutomationContractRC1130cTests(unittest.TestCase):
    def test_lifespan_starts_background_update_only_with_runtime(self):
        text = (ROOT / "app/backend/application.py").read_text(encoding="utf-8")
        self.assertIn("start_startup_full_update", text)
        self.assertIn("app.state.startup_update_thread", text)
        self.assertIn("if initialize_runtime:", text)

    def test_process_guard_protects_manual_and_startup_full_update(self):
        text = (ROOT / "app/backend/automation.py").read_text(encoding="utf-8")
        self.assertIn("_FULL_UPDATE_LOCK", text)
        self.assertIn("acquire(blocking=False)", text)
        self.assertIn("include_xtb=False", text)

    def test_web_policy_reports_startup_automation(self):
        backend = (ROOT / "app/backend/automation.py").read_text(encoding="utf-8")
        frontend = (ROOT / "app/frontend/automation.js").read_text(encoding="utf-8")
        self.assertIn('"startup_update": "AUTO_BACKEND_START"', backend)
        self.assertIn("AUTO_BACKEND_START", frontend)


if __name__ == "__main__":
    unittest.main()
