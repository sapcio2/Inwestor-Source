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
from app.database.db import init_schema


class ProfileMigrationExecutorTests(unittest.TestCase):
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

        self._create_database(self.db_path, 406, "OLD")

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
    def _create_database(path: Path, version: int, marker: str) -> None:
        connection = sqlite3.connect(path)
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA foreign_keys = ON")

        init_schema(connection)

        connection.execute(
            "DELETE FROM schema_migrations WHERE version > ?",
            (version,),
        )

        connection.execute(
            "CREATE TABLE IF NOT EXISTS marker(value TEXT)"
        )
        connection.execute("DELETE FROM marker")
        connection.execute(
            "INSERT INTO marker VALUES(?)",
            (marker,),
        )

        connection.commit()
        connection.close()

    @staticmethod
    def _schema_version(path: Path) -> int:
        connection = sqlite3.connect(path)
        value = connection.execute(
            "SELECT MAX(version) FROM schema_migrations"
        ).fetchone()[0]
        connection.close()
        return int(value)

    @staticmethod
    def _marker(path: Path) -> str:
        connection = sqlite3.connect(path)
        value = connection.execute(
            "SELECT value FROM marker"
        ).fetchone()[0]
        connection.close()
        return value

    def _profile(
        self,
        root: Path,
        *,
        database_version: int,
        manifest_version: int | None = None,
    ) -> Path:
        source_db = root / "source.db"
        self._create_database(source_db, database_version, "NEW")
        database = source_db.read_bytes()
        archive_path = root / "profile.inv"

        manifest_schema = (
            database_version
            if manifest_version is None
            else manifest_version
        )

        manifest = {
            "format": "inwestor-profile",
            "format_version": 1,
            "app_version": "4.0 RC1",
            "created_at": "2026-08-01T12:00:00",
            "profile_id": "migration-test",
            "database_schema_version": manifest_schema,
            "includes": {
                "database": True,
                "config": False,
                "scanner_universe": False,
                "reports": False,
                "backups": False,
                "xtb": False,
                "logs": False,
            },
            "file_count": 1,
            "files": [
                {
                    "path": "profile/data/inwestor.db",
                    "size_bytes": len(database),
                    "sha256": hashlib.sha256(database).hexdigest(),
                }
            ],
        }

        with zipfile.ZipFile(
            archive_path,
            "w",
            zipfile.ZIP_DEFLATED,
        ) as archive:
            archive.writestr("profile/data/inwestor.db", database)
            archive.writestr(
                profile_manager.PROFILE_MANIFEST,
                json.dumps(manifest),
            )

        return archive_path

    def test_older_database_is_migrated_before_restore(self):
        with tempfile.TemporaryDirectory() as tmp:
            source = self._profile(Path(tmp), database_version=405)
            result = profile_manager.import_profile(source)

        self.assertEqual(self._schema_version(self.db_path), 406)
        self.assertEqual(self._marker(self.db_path), "NEW")
        self.assertTrue(result["migration"]["executed"])
        self.assertEqual(result["migration"]["schema_before"], 405)
        self.assertEqual(result["migration"]["schema_after"], 406)

    def test_current_database_skips_migration(self):
        with tempfile.TemporaryDirectory() as tmp:
            source = self._profile(Path(tmp), database_version=406)
            result = profile_manager.import_profile(source)

        self.assertFalse(result["migration"]["executed"])
        self.assertEqual(result["migration"]["direction"], "current")

    def test_newer_database_is_rejected_before_restore(self):
        with tempfile.TemporaryDirectory() as tmp:
            source = self._profile(Path(tmp), database_version=407)
            with self.assertRaisesRegex(ValueError, "nowszą wersję"):
                profile_manager.import_profile(source)

        self.assertEqual(self._schema_version(self.db_path), 406)
        self.assertEqual(self._marker(self.db_path), "OLD")

    def test_manifest_database_version_mismatch_is_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            source = self._profile(
                Path(tmp),
                database_version=405,
                manifest_version=404,
            )
            with self.assertRaisesRegex(ValueError, "nie zgadza się"):
                profile_manager.import_profile(source)

        self.assertEqual(self._marker(self.db_path), "OLD")

    def test_failed_migration_keeps_current_database(self):
        with tempfile.TemporaryDirectory() as tmp:
            source = self._profile(Path(tmp), database_version=405)

            with patch.object(
                profile_manager,
                "migrate",
                side_effect=RuntimeError("forced migration failure"),
            ):
                with self.assertRaisesRegex(
                    RuntimeError,
                    "forced migration failure",
                ):
                    profile_manager.import_profile(source)

        self.assertEqual(self._schema_version(self.db_path), 406)
        self.assertEqual(self._marker(self.db_path), "OLD")


if __name__ == "__main__":
    unittest.main()
