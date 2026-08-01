from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from app.services.backup_manager import (
    BACKUP_KIND_AUTOMATIC,
    BACKUP_KIND_MANUAL,
    backup_kind_label,
    delete_managed_backup,
    detect_backup_kind,
    is_managed_backup,
    open_directory,
)


class BackupManagerTests(unittest.TestCase):
    def test_detects_automatic_and_manual_backup(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            auto = root / "backup"
            manual = root / "exports"
            auto.mkdir()
            manual.mkdir()
            auto_file = auto / "auto.inv"
            manual_file = manual / "manual.inv"
            auto_file.write_bytes(b"a")
            manual_file.write_bytes(b"m")

            self.assertEqual(
                detect_backup_kind(auto_file, automatic_directory=auto),
                BACKUP_KIND_AUTOMATIC,
            )
            self.assertEqual(
                detect_backup_kind(manual_file, automatic_directory=auto),
                BACKUP_KIND_MANUAL,
            )

    def test_labels_are_user_friendly(self):
        self.assertEqual(backup_kind_label("automatic"), "Automatyczny")
        self.assertEqual(backup_kind_label("manual"), "Ręczny")

    def test_delete_removes_only_managed_inv_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            managed = root / "managed"
            outside = root / "outside"
            managed.mkdir()
            outside.mkdir()
            allowed = managed / "profile.inv"
            forbidden = outside / "profile.inv"
            allowed.write_bytes(b"x")
            forbidden.write_bytes(b"x")

            self.assertTrue(is_managed_backup(allowed, [managed]))
            delete_managed_backup(allowed, directories=[managed])
            self.assertFalse(allowed.exists())

            with self.assertRaises(ValueError):
                delete_managed_backup(forbidden, directories=[managed])
            self.assertTrue(forbidden.exists())

    @patch("app.services.backup_manager.subprocess.Popen")
    def test_open_directory_uses_xdg_open(self, popen_mock):
        with tempfile.TemporaryDirectory() as tmp:
            open_directory(Path(tmp))
        self.assertEqual(popen_mock.call_args.args[0][0], "xdg-open")


if __name__ == "__main__":
    unittest.main()
