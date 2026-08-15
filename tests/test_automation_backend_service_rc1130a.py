from __future__ import annotations

import sqlite3
import unittest

from app.backend.automation import (
    automation_recent_runs,
    automation_run_details,
    automation_settings,
    automation_status,
)


class AutomationBackendServiceRC1130aTests(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(":memory:")
        self.db.row_factory = sqlite3.Row
        self.db.executescript("""
            CREATE TABLE automation_settings(key TEXT PRIMARY KEY,value TEXT NOT NULL);
            CREATE TABLE automation_runs(
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                started_at TEXT NOT NULL, finished_at TEXT, status TEXT NOT NULL,
                mode TEXT NOT NULL, summary TEXT DEFAULT '', duration_seconds REAL DEFAULT 0
            );
            CREATE TABLE automation_tasks(
                id INTEGER PRIMARY KEY AUTOINCREMENT, run_id INTEGER NOT NULL,
                task_name TEXT NOT NULL, started_at TEXT NOT NULL, finished_at TEXT,
                status TEXT NOT NULL, processed_count INTEGER DEFAULT 0,
                message TEXT DEFAULT '', error TEXT DEFAULT '', duration_seconds REAL DEFAULT 0
            );
            INSERT INTO automation_settings VALUES('auto_quotes','1');
            INSERT INTO automation_settings VALUES('quote_stale_hours','36');
            INSERT INTO automation_runs(started_at,finished_at,status,mode,summary,duration_seconds)
            VALUES('2026-07-26T11:43:29',NULL,'RUNNING','FULL','',0.0);
            INSERT INTO automation_runs(started_at,finished_at,status,mode,summary,duration_seconds)
            VALUES('2026-08-13T19:00:00','2026-08-13T19:02:00','SUCCESS','FULL','OK',120.0);
            INSERT INTO automation_tasks(run_id,task_name,started_at,status,processed_count,message)
            VALUES(2,'NOTOWANIA','2026-08-13T19:00:10','SUCCESS',10,'OK');
        """)

    def tearDown(self):
        self.db.close()

    def test_superseded_running_row_is_stale_not_active(self):
        data = automation_status(self.db)
        self.assertFalse(data["running"])
        self.assertIsNone(data["active_run"])
        self.assertEqual(data["latest_run"]["id"], 2)
        self.assertEqual(data["latest_run"]["status"], "SUCCESS")
        self.assertEqual(data["stale_run_count"], 0)
        self.assertEqual(data["stale_runs"], [])
        row = self.db.execute(
            "SELECT status, finished_at FROM automation_runs WHERE id=1"
        ).fetchone()
        self.assertEqual(row["status"], "INTERRUPTED")
        self.assertTrue(row["finished_at"])

    def test_newest_running_row_is_active(self):
        self.db.execute(
            "INSERT INTO automation_runs(started_at,finished_at,status,mode,summary,duration_seconds) "
            "VALUES('2026-08-13T20:00:00',NULL,'RUNNING','FULL','',0.0)"
        )
        self.db.commit()
        data = automation_status(self.db)
        self.assertTrue(data["running"])
        self.assertEqual(data["active_run"]["id"], 3)
        self.assertEqual(data["latest_run"]["id"], 3)
        self.assertEqual(data["stale_run_count"], 0)
        row = self.db.execute(
            "SELECT status FROM automation_runs WHERE id=1"
        ).fetchone()
        self.assertEqual(row["status"], "INTERRUPTED")

    def test_runs_and_details(self):
        runs = automation_recent_runs(self.db, limit=1)
        self.assertEqual(runs["items"][0]["id"], 2)
        detail = automation_run_details(self.db, run_id=2)
        self.assertEqual(detail["tasks"][0]["task_name"], "NOTOWANIA")

    def test_missing_run(self):
        with self.assertRaises(ValueError):
            automation_run_details(self.db, run_id=999)

    def test_settings(self):
        data = automation_settings(self.db)
        self.assertEqual(data["settings"]["quote_stale_hours"], "36")
        self.assertIn("BACKUP", data["tasks"])


if __name__ == "__main__":
    unittest.main()
