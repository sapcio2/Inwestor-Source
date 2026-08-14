from __future__ import annotations

import sqlite3
import unittest
from unittest.mock import patch

from app.backend import automation as backend_automation


class WebAwareFullUpdateRC1130bTests(unittest.TestCase):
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
            INSERT INTO automation_settings VALUES('auto_import_xtb','1');
            INSERT INTO automation_settings VALUES('auto_quotes','1');
        """)

    def tearDown(self):
        self.db.close()

    def test_web_full_update_explicitly_excludes_xtb(self):
        with patch("app.backend.automation.run_full_update") as run:
            run.return_value = {"run_id": 1, "status": "SUCCESS", "failures": []}
            result = backend_automation.automation_run_full_update(self.db)
        self.assertEqual(result["status"], "SUCCESS")
        run.assert_called_once_with(self.db, include_xtb=False)

    def test_web_status_exposes_manual_xtb_policy_and_hides_xtb_task(self):
        data = backend_automation.automation_status(self.db)
        self.assertEqual(data["web_policy"]["xtb_import"], "MANUAL_WEB")
        self.assertFalse(data["web_policy"]["full_update_includes_xtb"])
        self.assertNotIn("IMPORT_XTB", data["tasks"])
        self.assertIn("NOTOWANIA", data["tasks"])


if __name__ == "__main__":
    unittest.main()
