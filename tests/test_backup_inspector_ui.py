from pathlib import Path
import unittest


class BackupInspectorUiTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.source = Path(
            "app/ui/profile_tab.py"
        ).read_text(encoding="utf-8")

    def test_registers_inspector_buttons(self):
        self.assertIn(
            "Sprawdź zaznaczony backup",
            self.source,
        )
        self.assertIn(
            "Przywróć zaznaczony backup",
            self.source,
        )

    def test_selection_opens_inspection(self):
        self.assertIn(
            '"<<TreeviewSelect>>"',
            self.source,
        )
        self.assertIn(
            "self._show_backup_inspection(path)",
            self.source,
        )

    def test_restore_uses_selected_path(self):
        self.assertIn(
            "def restore_selected_backup",
            self.source,
        )
        self.assertIn(
            "self._restore_from_path(path)",
            self.source,
        )

    def test_details_panel_contains_core_fields(self):
        for label in (
            "Status",
            "Wersja Inwestora",
            "Schema bazy",
            "Identyfikator profilu",
        ):
            self.assertIn(label, self.source)


if __name__ == "__main__":
    unittest.main()
