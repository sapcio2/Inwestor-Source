from __future__ import annotations
import sqlite3
import unittest
from app.backend.application import create_app
from app.backend.config import BackendSettings
from app.database.db import init_schema

class HA10aFix2RegressionTests(unittest.TestCase):
    def test_minimal_schema_can_delete_user_without_report_publications(self):
        conn = sqlite3.connect(":memory:")
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys=ON")
        init_schema(conn)
        conn.execute("DROP TABLE IF EXISTS report_publications")
        conn.execute("""INSERT INTO auth_users(
            id,username,display_name,password_hash,role,enabled,
            must_change_password,created_at,updated_at,last_login_at
        ) VALUES(91,'ha10afix2','HA10a FIX2','x','USER',1,0,'2026-09-16','2026-09-16','')""")
        conn.commit()
        conn.execute("DELETE FROM auth_users WHERE id=91")
        conn.commit()
        self.assertIsNone(conn.execute("SELECT 1 FROM auth_users WHERE id=91").fetchone())
        conn.close()

    def test_report_events_openapi_is_documented_readonly_get(self):
        schema = create_app(settings=BackendSettings(), initialize_runtime=False).openapi()
        path = "/api/v1/home-assistant/report-events"
        self.assertIn(path, schema["paths"])
        methods = {m for m in schema["paths"][path] if not m.startswith("x-")}
        self.assertEqual(methods, {"get"})
        op = schema["paths"][path]["get"]
        self.assertEqual(op["operationId"], "home_assistant.report_events")
        self.assertEqual(op["tags"], ["Home Assistant"])
        self.assertTrue(op["summary"])
        self.assertTrue(op["description"])

if __name__ == "__main__":
    unittest.main()
