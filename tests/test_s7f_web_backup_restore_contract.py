from pathlib import Path
import unittest


class S7fWebBackupRestoreContractTests(unittest.TestCase):
    def test_backend_route_is_admin_only_and_reuses_profile_engine(self):
        text = Path("app/backend/routes/profile_backup.py").read_text(encoding="utf-8")
        self.assertIn("Depends(administrator)", text)
        self.assertIn(
            "from app.ui.backup_center_model import inspect_backup_file",
            text,
        )
        self.assertNotIn(
            "from app.services.backup_manager import inspect_backup_file",
            text,
        )
        self.assertIn("export_profile(", text)
        self.assertIn("inspect_backup_file(", text)
        self.assertIn("import_profile(", text)
        self.assertIn('x_inwestor_restore_confirm != "RESTORE"', text)

    def test_application_registers_router(self):
        text = Path("app/backend/application.py").read_text(encoding="utf-8")
        self.assertIn("profile_backup_router", text)
        self.assertIn("application.include_router(profile_backup_router)", text)

    def test_web_ui_exposes_backup_and_guarded_restore(self):
        html = Path("app/frontend/index.html").read_text(encoding="utf-8")
        js = Path("app/frontend/profile_backup.js").read_text(encoding="utf-8")
        self.assertIn('id="profile-backup-panel"', html)
        self.assertIn('id="profile-backup-export"', html)
        self.assertIn('id="profile-backup-file"', html)
        self.assertIn('id="profile-backup-restore"', html)
        self.assertIn("X-Inwestor-Restore-Confirm", js)
        self.assertIn("window.confirm", js)


if __name__ == "__main__":
    unittest.main()
