from __future__ import annotations

from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]


class WebAwareFullUpdateFrontendRC1130bTests(unittest.TestCase):
    def test_web_full_update_is_wired_and_xtb_is_manual(self):
        api = (ROOT / "app/frontend/api.js").read_text(encoding="utf-8")
        app = (ROOT / "app/frontend/app.js").read_text(encoding="utf-8")
        html = (ROOT / "app/frontend/index.html").read_text(encoding="utf-8")
        view = (ROOT / "app/frontend/automation.js").read_text(encoding="utf-8")
        self.assertIn("/api/v1/automation/status", api)
        self.assertIn("/api/v1/automation/full-update", api)
        self.assertIn('data-view-target="automation-view"', html)
        self.assertIn('id="automation-run-full-update"', html)
        self.assertIn("XTB nie jest częścią tego przebiegu", view)
        self.assertIn("AutomationView", app)

    def test_xtb_xlsx_web_import_remains_available(self):
        html = (ROOT / "app/frontend/index.html").read_text(encoding="utf-8")
        backend = (ROOT / "app/backend/xtb_import.py").read_text(encoding="utf-8")
        self.assertIn(".xlsx", html)
        self.assertIn('ALLOWED_SUFFIXES = {".csv", ".xlsx"}', backend)


if __name__ == "__main__":
    unittest.main()
