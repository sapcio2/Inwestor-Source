from pathlib import Path
import unittest


class ProfileBackupRetentionIntegrationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.source = Path(
            "app/services/profile_manager.py"
        ).read_text(encoding="utf-8")

    def test_profile_manager_imports_retention(self):
        self.assertIn("apply_backup_retention", self.source)

    def test_preimport_backup_runs_retention(self):
        start = self.source.index("def _backup_current_profile")
        end = self.source.index("\ndef ", start + 5)
        block = self.source[start:end]

        self.assertIn("export_profile(", block)
        self.assertIn("apply_backup_retention(BACKUP_DIR)", block)
        self.assertLess(
            block.index("export_profile("),
            block.index("apply_backup_retention(BACKUP_DIR)"),
        )


if __name__ == "__main__":
    unittest.main()
