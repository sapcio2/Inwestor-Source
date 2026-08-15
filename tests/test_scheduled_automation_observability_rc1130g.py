from __future__ import annotations
import sqlite3
import unittest
from pathlib import Path
from app.backend.automation import automation_status, record_scheduled_quote_run

ROOT = Path(__file__).resolve().parents[1]

class ScheduledAutomationObservabilityRC1130gTests(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(":memory:")
        self.db.row_factory = sqlite3.Row
        self.db.executescript("""
            CREATE TABLE automation_settings(key TEXT PRIMARY KEY,value TEXT NOT NULL);
            CREATE TABLE automation_runs(id INTEGER PRIMARY KEY AUTOINCREMENT,started_at TEXT NOT NULL,finished_at TEXT,status TEXT NOT NULL,mode TEXT NOT NULL,summary TEXT DEFAULT '',duration_seconds REAL DEFAULT 0);
            INSERT INTO automation_settings VALUES('auto_quotes','1');
            INSERT INTO automation_runs(started_at,finished_at,status,mode,summary,duration_seconds)
            VALUES('2026-08-14T20:20:40','2026-08-14T20:31:28','SUCCESS','FULL','OK',647.0);
        """)

    def tearDown(self): self.db.close()

    def test_scheduled_quote_result_is_persisted_separately_from_full_runs(self):
        record_scheduled_quote_run(self.db, scope="GPW", slot="GPW:2026-08-15T09:00", result={
            "started_at":"2026-08-15T09:00:01", "finished_at":"2026-08-15T09:00:03",
            "targets":80, "updated":79, "failed_count":1, "duration_ms":2100,
        })
        data = automation_status(self.db)
        latest = data["scheduled_quotes"]["latest"]
        self.assertEqual(latest["scope"], "GPW")
        self.assertEqual(latest["status"], "PARTIAL")
        self.assertEqual(latest["updated"], 79)
        self.assertEqual(data["latest_run"]["mode"], "FULL")

    def test_failed_scheduled_quote_is_observable(self):
        record_scheduled_quote_run(self.db, scope="USA", slot="USA:2026-08-15T15:30", error="provider unavailable")
        latest = automation_status(self.db)["scheduled_quotes"]["latest"]
        self.assertEqual(latest["status"], "FAILED")
        self.assertIn("provider unavailable", latest["error"])

    def test_scheduler_wires_scope_and_slot_to_observability(self):
        source = (ROOT / "app/backend/scheduled_automation.py").read_text(encoding="utf-8")
        self.assertIn("self._run_quotes(action.scope, action.slot)", source)
        self.assertIn("record_scheduled_quote_run(connection, scope=scope, slot=slot, result=result)", source)
        self.assertIn("record_scheduled_quote_run(connection, scope=scope, slot=slot, error=str(exc))", source)

    def test_frontend_shows_latest_automatic_refresh(self):
        source = (ROOT / "app/frontend/automation.js").read_text(encoding="utf-8")
        self.assertIn("scheduled_quotes?.latest", source)
        self.assertIn("Ostatni auto-refresh", source)
        self.assertIn("scheduledQuotes.updated", source)
        self.assertIn("scheduledQuotes.targets", source)

if __name__ == "__main__": unittest.main()
