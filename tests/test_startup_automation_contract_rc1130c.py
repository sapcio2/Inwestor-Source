from __future__ import annotations

from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]


class StartupAutomationContractRC1130cTests(unittest.TestCase):
    def test_lifespan_starts_scheduler_only_with_runtime(self):
        text = (ROOT / "app/backend/application.py").read_text(encoding="utf-8")
        self.assertIn("start_scheduled_automation", text)
        self.assertIn("app.state.scheduled_automation", text)
        self.assertIn("if initialize_runtime:", text)

    def test_process_guard_protects_manual_and_startup_full_update(self):
        text = (ROOT / "app/backend/automation.py").read_text(encoding="utf-8")
        self.assertIn("_FULL_UPDATE_LOCK", text)
        self.assertIn("acquire(blocking=False)", text)
        self.assertIn("include_xtb=False", text)

    def test_web_policy_reports_scheduled_automation(self):
        backend = (ROOT / "app/backend/automation.py").read_text(encoding="utf-8")
        frontend = (ROOT / "app/frontend/automation.js").read_text(encoding="utf-8")
        self.assertIn('"startup_update": "SCHEDULED_03_00"', backend)
        self.assertIn("SCHEDULED_03_00", backend)


if __name__ == "__main__":
    unittest.main()
