from pathlib import Path
from types import SimpleNamespace
import sqlite3
import unittest

from fastapi import HTTPException

from app.backend.routes.home_assistant import home_assistant_report_notifications

ROOT = Path(__file__).resolve().parents[1]


class FakeApi:
    def __init__(self, connection, source_user_id=2):
        self.connection = connection
        self._source_user_id = source_user_id

    def home_assistant_source_user_id(self, reader_user_id):
        return self._source_user_id

    def watchlist_items(self, enabled_only=True, user_id=None):
        return []


class ReportNotificationsHARC13bTests(unittest.TestCase):
    def test_route_contract_present(self):
        text = (ROOT / "app/backend/routes/home_assistant.py").read_text()
        self.assertIn('"/report-notifications"', text)
        self.assertIn('operation_id="home_assistant.report_notifications"', text)
        self.assertIn("home_assistant_source_user_id", text)
        self.assertIn("build_report_center", text)

    def test_no_grant_is_forbidden(self):
        identity = SimpleNamespace(user={"id": 4})
        api = FakeApi(sqlite3.connect(":memory:"), source_user_id=None)
        with self.assertRaises(HTTPException) as ctx:
            home_assistant_report_notifications(identity=identity, api=api)
        self.assertEqual(ctx.exception.status_code, 403)

    def test_helper_is_read_only_and_does_not_predict(self):
        text = (ROOT / "app/backend/routes/home_assistant.py").read_text().lower()
        self.assertIn('"read_only": true', text)
        self.assertIn("0 <= days <= 3", text)
        self.assertIn("has_financial_statement", text)
        self.assertNotIn("estimated_report", text)
        self.assertNotIn("predicted_report", text)

    def test_source_user_is_explicitly_returned(self):
        text = (ROOT / "app/backend/routes/home_assistant.py").read_text()
        self.assertIn('"source_user_id": int(source_user_id)', text)
        self.assertIn('payload["reader_user_id"] = reader_user_id', text)


if __name__ == "__main__":
    unittest.main()
