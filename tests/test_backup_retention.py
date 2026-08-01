from pathlib import Path
import json
import os
import tempfile
import unittest

from app.services.backup_retention import (
    DEFAULT_AUTOMATIC_BACKUP_LIMIT,
    apply_backup_retention,
    load_retention_limit,
    normalize_retention_limit,
    save_retention_limit,
)


class BackupRetentionTests(unittest.TestCase):
    def _backup(self, root: Path, name: str, mtime: int) -> Path:
        path = root / name
        path.write_bytes(name.encode())
        os.utime(path, (mtime, mtime))
        return path

    def test_normalize_clamps_to_safe_range(self):
        self.assertEqual(normalize_retention_limit(0), 1)
        self.assertEqual(normalize_retention_limit(999), 200)
        self.assertEqual(
            normalize_retention_limit("bad"),
            DEFAULT_AUTOMATIC_BACKUP_LIMIT,
        )

    def test_load_returns_default_without_config(self):
        with tempfile.TemporaryDirectory() as tmp:
            self.assertEqual(
                load_retention_limit(Path(tmp) / "config.json"),
                DEFAULT_AUTOMATIC_BACKUP_LIMIT,
            )

    def test_save_preserves_other_configuration(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "config.json"
            path.write_text(
                json.dumps({
                    "theme": "dark",
                    "watchlist": {"columns": ["ticker"]},
                }),
                encoding="utf-8",
            )

            save_retention_limit(12, path)
            data = json.loads(path.read_text(encoding="utf-8"))

        self.assertEqual(data["theme"], "dark")
        self.assertEqual(data["watchlist"]["columns"], ["ticker"])
        self.assertEqual(
            data["backup"]["automatic_retention_limit"],
            12,
        )

    def test_load_reads_saved_limit(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "config.json"
            save_retention_limit(7, path)
            self.assertEqual(load_retention_limit(path), 7)

    def test_retention_deletes_oldest_backups(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            newest = self._backup(root, "auto_3.inv", 300)
            middle = self._backup(root, "auto_2.inv", 200)
            oldest = self._backup(root, "auto_1.inv", 100)

            result = apply_backup_retention(root, limit=2)

            self.assertTrue(newest.exists())
            self.assertTrue(middle.exists())
            self.assertFalse(oldest.exists())
            self.assertEqual(result.deleted, (oldest,))

    def test_latest_before_import_is_protected(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            newest = self._backup(root, "auto_newest.inv", 400)
            protected = self._backup(
                root,
                "profile_before_import_20260801.inv",
                200,
            )
            old = self._backup(root, "auto_old.inv", 100)

            result = apply_backup_retention(root, limit=1)

            self.assertTrue(newest.exists())
            self.assertTrue(protected.exists())
            self.assertFalse(old.exists())
            self.assertIn(protected, result.protected)

    def test_manual_directory_is_not_touched(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            automatic = root / "backup"
            manual = root / "exports"
            automatic.mkdir()
            manual.mkdir()

            manual_file = self._backup(manual, "manual.inv", 10)
            self._backup(automatic, "auto_2.inv", 20)
            self._backup(automatic, "auto_1.inv", 10)

            apply_backup_retention(automatic, limit=1)
            self.assertTrue(manual_file.exists())

    def test_empty_directory_is_safe(self):
        with tempfile.TemporaryDirectory() as tmp:
            result = apply_backup_retention(Path(tmp), limit=5)

        self.assertEqual(result.total_before, 0)
        self.assertEqual(result.total_after, 0)
        self.assertEqual(result.deleted, ())


if __name__ == "__main__":
    unittest.main()
