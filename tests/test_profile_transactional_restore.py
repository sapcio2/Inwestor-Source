from __future__ import annotations

from pathlib import Path
import hashlib
import json
import sqlite3
import tempfile
import unittest
from unittest.mock import patch
import zipfile

import app.services.profile_manager as profile_manager


class ProfileTransactionalRestoreTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        root = Path(self.temp.name)

        self.data_dir = root / "data"
        self.config_dir = root / "config"
        self.state_dir = root / "state"
        self.reports_dir = self.data_dir / "reports"
        self.backup_dir = self.data_dir / "backup"
        self.xtb_dir = self.data_dir / "xtb"
        self.exports_dir = self.data_dir / "exports"

        for directory in (
            self.data_dir,
            self.config_dir,
            self.state_dir,
            self.reports_dir,
            self.backup_dir,
            self.xtb_dir,
            self.exports_dir,
        ):
            directory.mkdir(parents=True, exist_ok=True)

        self.db_path = self.data_dir / "inwestor.db"
        self.config_path = self.config_dir / "config.json"
        self.scanner_path = self.data_dir / "scanner_universe.csv"

        self._create_database(self.db_path, "OLD")
        self.config_path.write_text('{"profile": "old"}', encoding="utf-8")
        self.scanner_path.write_text("old-scanner", encoding="utf-8")
        (self.reports_dir / "old.txt").write_text("old-report", encoding="utf-8")
        (self.xtb_dir / "old.csv").write_text("old-xtb", encoding="utf-8")

        self.patchers = [
            patch.object(profile_manager, "USER_DATA_DIR", self.data_dir),
            patch.object(profile_manager, "USER_CONFIG_DIR", self.config_dir),
            patch.object(profile_manager, "USER_STATE_DIR", self.state_dir),
            patch.object(profile_manager, "DB_PATH", self.db_path),
            patch.object(profile_manager, "REPORTS_DIR", self.reports_dir),
            patch.object(profile_manager, "BACKUP_DIR", self.backup_dir),
            patch.object(profile_manager, "XTB_DIR", self.xtb_dir),
            patch.object(profile_manager, "EXPORTS_DIR", self.exports_dir),
            patch.object(profile_manager, "USER_CONFIG_PATH", self.config_path),
            patch.object(profile_manager, "USER_SCANNER_PATH", self.scanner_path),
            patch.object(profile_manager, "ensure_user_directories", lambda: None),
            patch.object(
                profile_manager,
                "_backup_current_profile",
                return_value=self.backup_dir / "before.inv",
            ),
        ]

        for patcher in self.patchers:
            patcher.start()

    def tearDown(self):
        for patcher in reversed(self.patchers):
            patcher.stop()
        self.temp.cleanup()

    @staticmethod
    def _create_database(path: Path, marker: str) -> None:
        connection = sqlite3.connect(path)
        connection.execute(
            "CREATE TABLE schema_migrations("
            "version INTEGER PRIMARY KEY,"
            "applied_at TEXT,"
            "description TEXT"
            ")"
        )
        connection.execute("INSERT INTO schema_migrations VALUES(406, '', '')")
        connection.execute("CREATE TABLE marker(value TEXT)")
        connection.execute("INSERT INTO marker VALUES(?)", (marker,))
        connection.commit()
        connection.close()

    @staticmethod
    def _database_marker(path: Path) -> str:
        connection = sqlite3.connect(path)
        value = connection.execute("SELECT value FROM marker").fetchone()[0]
        connection.close()
        return value

    def _profile(self, root: Path) -> Path:
        source_db = root / "new.db"
        self._create_database(source_db, "NEW")

        members = {
            "profile/data/inwestor.db": source_db.read_bytes(),
            "profile/config/config.json": b'{"profile": "new"}',
            "profile/data/scanner_universe.csv": b"new-scanner",
            "profile/data/reports/new.txt": b"new-report",
            "profile/data/xtb/new.csv": b"new-xtb",
        }
        manifest = {
            "format": "inwestor-profile",
            "format_version": 1,
            "app_version": "4.0 RC1",
            "created_at": "2026-08-01T12:00:00",
            "profile_id": "test-profile",
            "database_schema_version": 406,
            "includes": {
                "database": True,
                "config": True,
                "scanner_universe": True,
                "reports": True,
                "backups": False,
                "xtb": True,
                "logs": False,
            },
            "files": [
                {
                    "path": name,
                    "size_bytes": len(data),
                    "sha256": hashlib.sha256(data).hexdigest(),
                }
                for name, data in members.items()
            ],
        }
        manifest["file_count"] = len(manifest["files"])

        archive_path = root / "profile.inv"
        with zipfile.ZipFile(archive_path, "w", zipfile.ZIP_DEFLATED) as archive:
            for name, data in members.items():
                archive.writestr(name, data)
            archive.writestr(
                profile_manager.PROFILE_MANIFEST,
                json.dumps(manifest),
            )
        return archive_path

    def test_successful_restore_replaces_files_and_merges_directories(self):
        with tempfile.TemporaryDirectory() as tmp:
            source = self._profile(Path(tmp))
            result = profile_manager.import_profile(source)

        self.assertEqual(self._database_marker(self.db_path), "NEW")
        self.assertEqual(
            self.config_path.read_text(encoding="utf-8"),
            '{"profile": "new"}',
        )
        self.assertEqual(
            self.scanner_path.read_text(encoding="utf-8"),
            "new-scanner",
        )
        self.assertTrue((self.reports_dir / "old.txt").exists())
        self.assertTrue((self.reports_dir / "new.txt").exists())
        self.assertTrue((self.xtb_dir / "old.csv").exists())
        self.assertTrue((self.xtb_dir / "new.csv").exists())
        self.assertIn("database", result["imported"])
        self.assertTrue(result["transactional"])

    def test_failure_during_swap_rolls_back_previous_targets(self):
        with tempfile.TemporaryDirectory() as tmp:
            source = self._profile(Path(tmp))
            original_swap = profile_manager._swap_staged_path
            calls = {"count": 0}

            def failing_swap(staged, destination, rollback):
                calls["count"] += 1
                if calls["count"] == 2:
                    raise OSError("forced failure")
                return original_swap(staged, destination, rollback)

            with patch.object(
                profile_manager,
                "_swap_staged_path",
                side_effect=failing_swap,
            ):
                with self.assertRaisesRegex(OSError, "forced failure"):
                    profile_manager.import_profile(source)

        self.assertEqual(self._database_marker(self.db_path), "OLD")
        self.assertEqual(
            self.config_path.read_text(encoding="utf-8"),
            '{"profile": "old"}',
        )
        self.assertEqual(
            self.scanner_path.read_text(encoding="utf-8"),
            "old-scanner",
        )
        self.assertFalse((self.reports_dir / "new.txt").exists())
        self.assertFalse((self.xtb_dir / "new.csv").exists())

    def test_replace_database_false_stops_before_changes(self):
        with tempfile.TemporaryDirectory() as tmp:
            source = self._profile(Path(tmp))
            with self.assertRaises(FileExistsError):
                profile_manager.import_profile(
                    source,
                    replace_database=False,
                )

        self.assertEqual(self._database_marker(self.db_path), "OLD")
        self.assertEqual(
            self.config_path.read_text(encoding="utf-8"),
            '{"profile": "old"}',
        )


if __name__ == "__main__":
    unittest.main()
