from pathlib import Path
import unittest


class AsyncMigrationProfileIntegrationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.source = Path("app/ui/profile_tab.py").read_text(encoding="utf-8")

    def test_profile_tab_imports_progress_dialog(self):
        self.assertIn("MigrationProgressDialog", self.source)

    def test_restore_opens_progress_dialog(self):
        self.assertIn(
            "progress_dialog = MigrationProgressDialog(",
            self.source,
        )
        self.assertIn("state = progress_dialog.show()", self.source)

    def test_direct_execute_is_removed_from_profile_tab(self):
        self.assertNotIn("state = wizard.execute()", self.source)


if __name__ == "__main__":
    unittest.main()
