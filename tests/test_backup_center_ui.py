from __future__ import annotations

from pathlib import Path
import unittest


class BackupCenterUiTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.source = Path(
            "app/ui/profile_tab.py"
        ).read_text(encoding="utf-8")

    def test_uses_backup_center_title(self):
        self.assertIn(
            "Centrum backupów i migracji",
            self.source,
        )

    def test_registers_progressbar(self):
        self.assertIn(
            "ttk.Progressbar(",
            self.source,
        )

    def test_registers_backup_history_tree(self):
        self.assertIn(
            "self.history_tree = ttk.Treeview(",
            self.source,
        )

    def test_uses_timestamped_filename(self):
        self.assertIn(
            "initialfile=default_backup_filename()",
            self.source,
        )

    def test_displays_migration_result_after_restore(self):
        self.assertIn(
            'migration = result.get(',
            self.source,
        )
        self.assertIn(
            '"migration"',
            self.source,
        )


if __name__ == "__main__":
    unittest.main()
