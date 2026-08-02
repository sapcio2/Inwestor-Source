from __future__ import annotations

from pathlib import Path
import json
import tempfile
import unittest
from unittest.mock import patch
import zipfile

from app.ui.backup_center_model import (
    inspect_backup_file,
)


class BackupInspectorModelTests(unittest.TestCase):
    def _archive(
        self,
        root: Path,
        manifest: dict,
    ) -> Path:
        path = root / "backup.inv"

        with zipfile.ZipFile(path, "w") as archive:
            archive.writestr(
                "manifest.json",
                json.dumps(manifest),
            )

        return path

    def test_current_backup_is_reported_as_compatible(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = self._archive(
                Path(tmp),
                {
                    "format": "inwestor-profile",
                    "format_version": 1,
                    "app_version": "4.0 RC1",
                    "created_at": "2026-08-01T12:00:00",
                    "profile_id": "abc",
                    "database_schema_version": 407,
                    "file_count": 0,
                    "files": [],
                    "includes": {},
                },
            )

            with patch(
                "app.services.profile_manager."
                "TARGET_SCHEMA_VERSION",
                407,
            ):
                result = inspect_backup_file(path)

        self.assertTrue(result.compatible)
        self.assertFalse(result.migration_required)
        self.assertEqual(result.status, "current")
        self.assertEqual(result.profile_id, "abc")

    def test_older_backup_requires_migration(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = self._archive(
                Path(tmp),
                {
                    "format": "inwestor-profile",
                    "format_version": 1,
                    "app_version": "4.0 RC1",
                    "database_schema_version": 405,
                    "file_count": 0,
                    "files": [],
                    "includes": {},
                },
            )

            result = inspect_backup_file(path)

        self.assertTrue(result.compatible)
        self.assertTrue(result.migration_required)
        self.assertEqual(
            result.status,
            "migration_required",
        )

    def test_newer_backup_is_incompatible(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = self._archive(
                Path(tmp),
                {
                    "format": "inwestor-profile",
                    "format_version": 1,
                    "database_schema_version": 999,
                    "file_count": 0,
                    "files": [],
                    "includes": {},
                },
            )

            result = inspect_backup_file(path)

        self.assertFalse(result.compatible)
        self.assertEqual(
            result.status,
            "incompatible",
        )

    def test_invalid_file_returns_error_record(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "bad.inv"
            path.write_text(
                "not a zip",
                encoding="utf-8",
            )

            result = inspect_backup_file(path)

        self.assertEqual(result.status, "error")
        self.assertFalse(result.compatible)
        self.assertTrue(result.reason)


if __name__ == "__main__":
    unittest.main()
