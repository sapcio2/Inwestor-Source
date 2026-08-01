from pathlib import Path
import unittest


class BackupManagerUiTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.source = Path("app/ui/profile_tab.py").read_text(encoding="utf-8")

    def test_history_has_type_column(self):
        self.assertIn('text="Typ"', self.source)
        self.assertIn("record.kind_label", self.source)

    def test_buttons_are_registered(self):
        self.assertIn('text="Otwórz katalog"', self.source)
        self.assertIn('text="Usuń zaznaczony backup"', self.source)

    def test_delete_uses_managed_backup_guard(self):
        self.assertIn("delete_managed_backup(", self.source)
        self.assertIn("directories=(EXPORTS_DIR, BACKUP_DIR)", self.source)


if __name__ == "__main__":
    unittest.main()
