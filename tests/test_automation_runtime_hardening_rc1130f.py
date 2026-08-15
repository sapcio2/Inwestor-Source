from __future__ import annotations
import sqlite3
import unittest
from app.backend.automation import automation_status, reconcile_stale_automation_runs

class AutomationRuntimeHardeningRC1130fTests(unittest.TestCase):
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
            INSERT INTO automation_runs(started_at,finished_at,status,mode,summary,duration_seconds)
            VALUES('2026-08-14T19:25:36',NULL,'RUNNING','FULL','',0.0);
            INSERT INTO automation_runs(started_at,finished_at,status,mode,summary,duration_seconds)
            VALUES('2026-08-14T20:20:40','2026-08-14T20:31:28','SUCCESS','FULL','OK',647.0);
        """)

    def tearDown(self):
        self.db.close()

    def test_reconcile_closes_superseded_running(self):
        self.assertEqual(reconcile_stale_automation_runs(self.db), 1)
        row = self.db.execute("SELECT status,finished_at,summary FROM automation_runs WHERE id=1").fetchone()
        self.assertEqual(row["status"], "INTERRUPTED")
        self.assertTrue(row["finished_at"])
        self.assertIn("runtime reconciliation", row["summary"])

    def test_reconcile_is_idempotent(self):
        self.assertEqual(reconcile_stale_automation_runs(self.db), 1)
        self.assertEqual(reconcile_stale_automation_runs(self.db), 0)

    def test_status_removes_superseded_running_from_stale(self):
        data = automation_status(self.db)
        self.assertFalse(data["running"])
        self.assertIsNone(data["active_run"])
        self.assertEqual(data["latest_run"]["status"], "SUCCESS")
        self.assertEqual(data["stale_run_count"], 0)

    def test_newest_running_remains_active(self):
        self.db.execute(
            "INSERT INTO automation_runs(started_at,finished_at,status,mode,summary,duration_seconds) "
            "VALUES('2026-08-15T10:00:00',NULL,'RUNNING','FULL','',0.0)"
        )
        self.db.commit()
        data = automation_status(self.db)
        self.assertTrue(data["running"])
        self.assertEqual(data["active_run"]["id"], 3)
        self.assertEqual(data["latest_run"]["id"], 3)
        self.assertEqual(data["stale_run_count"], 0)

if __name__ == "__main__":
    unittest.main()
