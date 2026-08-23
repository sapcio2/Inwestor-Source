from pathlib import Path
import unittest


class S7tWebRestoreReloginUxTests(unittest.TestCase):
    def test_backend_reports_relogin_contract(self):
        text = Path(
            "app/backend/routes/profile_backup.py"
        ).read_text(encoding="utf-8")

        self.assertIn('"session_relogin_required": True', text)
        self.assertIn('"reload_after_restore": True', text)
        self.assertIn("Zaloguj się ponownie do", text)

    def test_frontend_reloads_after_successful_restore(self):
        text = Path(
            "app/frontend/profile_backup.js"
        ).read_text(encoding="utf-8")

        self.assertIn("function reloadForRestoredProfile", text)
        self.assertIn("window.location.reload()", text)
        self.assertIn("data.message", text)

    def test_frontend_has_bounded_restore_wait(self):
        text = Path(
            "app/frontend/profile_backup.js"
        ).read_text(encoding="utf-8")

        self.assertIn("const RESTORE_TIMEOUT_MS = 45000", text)
        self.assertIn("new AbortController()", text)
        self.assertIn("controller.abort()", text)
        self.assertIn("signal: controller.signal", text)

    def test_session_change_paths_force_relogin_reload(self):
        text = Path(
            "app/frontend/profile_backup.js"
        ).read_text(encoding="utf-8")

        for token in (
            'error?.name === "AbortError"',
            'detail.includes("HTTP 401")',
            'detail.includes("HTTP 403")',
            'detail.includes("Brak aktywnej sesji")',
            "reloadForRestoredProfile(",
        ):
            self.assertIn(token, text)

    def test_real_restore_error_reenables_button(self):
        text = Path(
            "app/frontend/profile_backup.js"
        ).read_text(encoding="utf-8")

        self.assertIn("if (button) button.disabled = false;", text)
        self.assertIn("Błąd przywracania:", text)


if __name__ == "__main__":
    unittest.main()
