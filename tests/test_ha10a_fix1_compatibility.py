from __future__ import annotations
import sqlite3
import unittest
from app.services.gpw_report_publication import reconcile_report_notification_events

class HA10aFix1CompatibilityTests(unittest.TestCase):
    def test_missing_calendar_event_owners_does_not_break_publication_pipeline(self):
        c = sqlite3.connect(":memory:")
        c.row_factory = sqlite3.Row
        c.executescript("""
        CREATE TABLE auth_users(id INTEGER PRIMARY KEY);
        INSERT INTO auth_users VALUES(2);
        CREATE TABLE calendar_events(id INTEGER PRIMARY KEY,ticker TEXT,company_name TEXT,event_type TEXT,event_date TEXT);
        INSERT INTO calendar_events VALUES(1,'PGE','PGE','RAPORT — WYNIKI','2026-09-15');
        CREATE TABLE report_publications(
            id INTEGER PRIMARY KEY AUTOINCREMENT,ticker TEXT NOT NULL,company_name TEXT NOT NULL DEFAULT '',
            event_date TEXT NOT NULL,published_at TEXT NOT NULL,title TEXT NOT NULL DEFAULT '',
            url TEXT NOT NULL DEFAULT '',source TEXT NOT NULL DEFAULT 'BANKIER_ESPI',
            detected_at TEXT NOT NULL,UNIQUE(ticker,event_date,source));
        INSERT INTO report_publications(ticker,company_name,event_date,published_at,title,url,source,detected_at)
        VALUES('PGE','PGE','2026-09-15','2026-09-15T19:00:00','PGE raport','u','BANKIER_ESPI','x');
        """)
        result = reconcile_report_notification_events(
            c, publications=[{"ticker":"PGE","event_date":"2026-09-15","source":"BANKIER_ESPI"}])
        self.assertEqual(result, {"observed":0,"events_created":0})
        self.assertEqual(c.execute("SELECT COUNT(*) FROM report_notification_events").fetchone()[0],0)

if __name__ == "__main__":
    unittest.main()
