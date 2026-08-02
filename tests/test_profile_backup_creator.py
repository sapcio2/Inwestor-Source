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


class ProfileBackupCreatorTests(unittest.TestCase):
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
            self.data_dir, self.config_dir, self.state_dir,
            self.reports_dir, self.backup_dir,
            self.xtb_dir, self.exports_dir,
        ):
            directory.mkdir(parents=True, exist_ok=True)

        self.db_path = self.data_dir / "inwestor.db"
        self.config_path = self.config_dir / "config.json"
        self.scanner_path = self.data_dir / "scanner_universe.csv"

        conn = sqlite3.connect(self.db_path)
        conn.execute(
            "CREATE TABLE schema_migrations("
            "version INTEGER PRIMARY KEY, applied_at TEXT, description TEXT)"
        )
        conn.execute("INSERT INTO schema_migrations VALUES(407, '', '')")
        conn.execute("CREATE TABLE positions(ticker TEXT PRIMARY KEY, quantity REAL)")
        conn.execute("INSERT INTO positions VALUES('PZU', 10)")
        conn.commit()
        conn.close()

        self.config_path.write_text('{"version": "4.0 RC1"}', encoding="utf-8")
        self.scanner_path.write_text("ticker,market\nPZU,GPW\n", encoding="utf-8")
        (self.reports_dir / "report.txt").write_text("report", encoding="utf-8")
        (self.xtb_dir / "history.csv").write_text("history", encoding="utf-8")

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
        ]
        for patcher in self.patchers:
            patcher.start()

    def tearDown(self):
        for patcher in reversed(self.patchers):
            patcher.stop()
        self.temp.cleanup()

    def test_export_creates_manifest_with_checksums(self):
        destination = self.exports_dir / "backup.inv"
        result = profile_manager.export_profile(destination)
        self.assertEqual(result["path"], str(destination))
        self.assertTrue(destination.exists())

        with zipfile.ZipFile(destination, "r") as archive:
            manifest = json.loads(
                archive.read(profile_manager.PROFILE_MANIFEST).decode("utf-8")
            )
            files = {item["path"]: item for item in manifest["files"]}
            db_data = archive.read("profile/data/inwestor.db")
            self.assertEqual(
                files["profile/data/inwestor.db"]["sha256"],
                hashlib.sha256(db_data).hexdigest(),
            )
            self.assertEqual(manifest["database_schema_version"], 407)
            self.assertEqual(manifest["file_count"], len(manifest["files"]))
            self.assertTrue(manifest["profile_id"])

        inspected = profile_manager.inspect_profile(destination)
        self.assertEqual(inspected["format"], "inwestor-profile")

    def test_database_snapshot_is_readable(self):
        destination = self.exports_dir / "backup.inv"
        profile_manager.export_profile(
            destination,
            include_reports=False,
            include_xtb=False,
        )
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "snapshot.db"
            with zipfile.ZipFile(destination, "r") as archive:
                target.write_bytes(archive.read("profile/data/inwestor.db"))
            conn = sqlite3.connect(target)
            integrity = conn.execute("PRAGMA integrity_check").fetchone()[0]
            count = conn.execute("SELECT COUNT(*) FROM positions").fetchone()[0]
            conn.close()
        self.assertEqual(integrity, "ok")
        self.assertEqual(count, 1)

    def test_export_replaces_destination_atomically(self):
        destination = self.exports_dir / "backup.inv"
        destination.write_text("old", encoding="utf-8")
        profile_manager.export_profile(
            destination,
            include_reports=False,
            include_xtb=False,
        )
        self.assertTrue(zipfile.is_zipfile(destination))
        self.assertFalse((self.exports_dir / "backup.inv.tmp").exists())

    def test_failed_validation_keeps_existing_destination(self):
        destination = self.exports_dir / "backup.inv"
        destination.write_bytes(b"old-profile")
        with patch.object(
            profile_manager,
            "_validate_created_profile",
            side_effect=ValueError("broken"),
        ):
            with self.assertRaisesRegex(ValueError, "broken"):
                profile_manager.export_profile(
                    destination,
                    include_reports=False,
                    include_xtb=False,
                )
        self.assertEqual(destination.read_bytes(), b"old-profile")
        self.assertFalse((self.exports_dir / "backup.inv.tmp").exists())


if __name__ == "__main__":
    unittest.main()
