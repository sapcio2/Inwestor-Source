from pathlib import Path
import unittest


class MigrationWizardProfileIntegrationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.source = Path("app/ui/profile_tab.py").read_text(encoding="utf-8")

    def test_profile_tab_imports_dialog(self):
        self.assertIn("MigrationWizardDialog", self.source)

    def test_restore_opens_wizard_dialog(self):
        self.assertIn("dialog = MigrationWizardDialog(", self.source)
        self.assertIn("if not dialog.show():", self.source)

    def test_restore_reuses_dialog_wizard(self):
        self.assertIn(
            "wizard = dialog.wizard",
            self.source,
        )
        self.assertIn(
            "progress_dialog = MigrationProgressDialog(",
            self.source,
        )
        self.assertIn(
            "state = progress_dialog.show()",
            self.source,
        )

if __name__ == "__main__":
    unittest.main()
