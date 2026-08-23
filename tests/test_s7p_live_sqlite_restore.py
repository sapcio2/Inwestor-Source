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


class S7pLiveSqliteRestoreTests(unittest.TestCase):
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
    def _initialize_database(
        connection: sqlite3.Connection,
        marker: str,
    ) -> None:
        connection.execute(
            "CREATE TABLE schema_migrations("
            "version INTEGER PRIMARY KEY,"
            "applied_at TEXT,"
            "description TEXT"
            ")"
        )
        connection.execute(
            "INSERT INTO schema_migrations VALUES(407, '', '')"
        )
        connection.execute("CREATE TABLE marker(value TEXT)")
        connection.execute(
            "INSERT INTO marker VALUES(?)",
            (marker,),
        )
        connection.commit()

    def _create_source_database(
        self,
        root: Path,
        marker: str,
    ) -> Path:
        path = root / "source.db"
        connection = sqlite3.connect(path)
        try:
            self._initialize_database(connection, marker)
        finally:
            connection.close()
        return path

    def _profile(self, root: Path, marker: str = "NEW") -> Path:
        source_db = self._create_source_database(root, marker)
        data = source_db.read_bytes()

        member = "profile/data/inwestor.db"
        manifest = {
            "format": "inwestor-profile",
            "format_version": 1,
            "app_version": "5.0 RC1",
            "created_at": "2026-08-23T12:00:00",
            "profile_id": "s7p-live-restore",
            "database_schema_version": 407,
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
                    "path": member,
                    "size_bytes": len(data),
                    "sha256": hashlib.sha256(data).hexdigest(),
                }
            ],
        }

        archive_path = root / "profile.inv"
        with zipfile.ZipFile(
            archive_path,
            "w",
            zipfile.ZIP_DEFLATED,
        ) as archive:
            archive.writestr(member, data)
            archive.writestr(
                profile_manager.PROFILE_MANIFEST,
                json.dumps(manifest),
            )
        return archive_path

    def _open_live_wal_database(self) -> sqlite3.Connection:
        connection = sqlite3.connect(self.db_path)
        mode = connection.execute(
            "PRAGMA journal_mode = WAL"
        ).fetchone()[0]
        self.assertEqual(str(mode).lower(), "wal")
        self._initialize_database(connection, "OLD")
        return connection

    def test_restore_succeeds_with_existing_open_wal_connection(self):
        live = self._open_live_wal_database()

        try:
            with tempfile.TemporaryDirectory() as tmp:
                source = self._profile(Path(tmp))
                result = profile_manager.import_profile(
                    source,
                    create_preimport_backup=False,
                )

            live.commit()
            marker = live.execute(
                "SELECT value FROM marker"
            ).fetchone()[0]

            self.assertEqual(marker, "NEW")
            self.assertIn("database", result["imported"])

            check = sqlite3.connect(self.db_path)
            try:
                integrity = check.execute(
                    "PRAGMA integrity_check"
                ).fetchone()[0]
                schema = check.execute(
                    "SELECT MAX(version) FROM schema_migrations"
                ).fetchone()[0]
            finally:
                check.close()

            self.assertEqual(str(integrity).lower(), "ok")
            self.assertEqual(schema, 407)
        finally:
            live.close()

    def test_active_database_is_not_swapped_by_path_rename(self):
        live = self._open_live_wal_database()
        original_swap = profile_manager._swap_staged_path

        try:
            with tempfile.TemporaryDirectory() as tmp:
                source = self._profile(Path(tmp))

                with patch.object(
                    profile_manager,
                    "_swap_staged_path",
                    wraps=original_swap,
                ) as swap:
                    profile_manager.import_profile(
                        source,
                        create_preimport_backup=False,
                    )

            database_destinations = [
                call.args[1]
                for call in swap.call_args_list
                if len(call.args) >= 2
            ]

            self.assertNotIn(
                self.db_path,
                database_destinations,
            )
        finally:
            live.close()

    def test_failed_live_restore_rolls_back_previous_database(self):
        live = self._open_live_wal_database()

        original_validate = (
            profile_manager._validate_live_database_connection
        )
        calls = {"count": 0}

        def fail_first_validation(connection):
            calls["count"] += 1
            if calls["count"] == 1:
                raise ValueError("forced live restore validation failure")
            return original_validate(connection)

        try:
            with tempfile.TemporaryDirectory() as tmp:
                source = self._profile(Path(tmp))

                with patch.object(
                    profile_manager,
                    "_validate_live_database_connection",
                    side_effect=fail_first_validation,
                ):
                    with self.assertRaisesRegex(
                        ValueError,
                        "forced live restore validation failure",
                    ):
                        profile_manager.import_profile(
                            source,
                            create_preimport_backup=False,
                        )

            live.commit()
            marker = live.execute(
                "SELECT value FROM marker"
            ).fetchone()[0]

            self.assertEqual(marker, "OLD")

            check = sqlite3.connect(self.db_path)
            try:
                integrity = check.execute(
                    "PRAGMA integrity_check"
                ).fetchone()[0]
            finally:
                check.close()

            self.assertEqual(str(integrity).lower(), "ok")
        finally:
            live.close()


if __name__ == "__main__":
    unittest.main()
