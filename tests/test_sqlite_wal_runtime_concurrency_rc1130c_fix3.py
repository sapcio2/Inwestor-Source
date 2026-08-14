from __future__ import annotations

import sqlite3
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from app.database import backup as backup_module
from app.database import db as db_module


class SQLiteWALRuntimeConcurrencyRC1130cFix3Tests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.db_path = self.root / "inwestor.db"
        self.backup_dir = self.root / "backup"

    def tearDown(self):
        self.tmp.cleanup()

    def _connect(self):
        with patch.object(db_module, "DB_PATH", self.db_path):
            return db_module.connect()

    def test_connect_enables_wal_and_runtime_pragmas(self):
        connection = self._connect()
        try:
            self.assertEqual(connection.execute("PRAGMA journal_mode").fetchone()[0].lower(), "wal")
            self.assertEqual(connection.execute("PRAGMA busy_timeout").fetchone()[0], 5000)
            self.assertEqual(connection.execute("PRAGMA synchronous").fetchone()[0], 1)
            self.assertEqual(connection.execute("PRAGMA foreign_keys").fetchone()[0], 1)
        finally:
            connection.close()

    def test_reader_remains_available_during_writer_transaction(self):
        writer = self._connect()
        reader = self._connect()
        try:
            writer.execute("CREATE TABLE sample(id INTEGER PRIMARY KEY, value TEXT)")
            writer.execute("INSERT INTO sample(value) VALUES('before')")
            writer.commit()

            writer.execute("BEGIN IMMEDIATE")
            writer.execute("INSERT INTO sample(value) VALUES('uncommitted')")

            rows = reader.execute("SELECT value FROM sample ORDER BY id").fetchall()
            self.assertEqual([row[0] for row in rows], ["before"])
        finally:
            try:
                writer.rollback()
            except sqlite3.Error:
                pass
            reader.close()
            writer.close()

    def test_backup_uses_sqlite_backup_api_and_is_readable(self):
        connection = self._connect()
        try:
            connection.execute("CREATE TABLE sample(id INTEGER PRIMARY KEY, value TEXT)")
            connection.execute("INSERT INTO sample(value) VALUES('committed')")
            connection.commit()
        finally:
            connection.close()

        with (
            patch.object(backup_module, "DB_PATH", self.db_path),
            patch.object(backup_module, "BACKUP_DIR", self.backup_dir),
            patch.object(db_module, "DB_PATH", self.db_path),
        ):
            destination = backup_module.backup_database()

        self.assertIsNotNone(destination)
        backup_connection = sqlite3.connect(destination)
        try:
            value = backup_connection.execute("SELECT value FROM sample").fetchone()[0]
            self.assertEqual(value, "committed")
        finally:
            backup_connection.close()


if __name__ == "__main__":
    unittest.main()
