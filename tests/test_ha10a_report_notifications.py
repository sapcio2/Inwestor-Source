from __future__ import annotations
import sqlite3, unittest
from types import SimpleNamespace
from fastapi import HTTPException
from app.services.gpw_report_publication import reconcile_report_notification_events, list_report_notification_events_after_id
from app.backend.routes.home_assistant import home_assistant_report_events

class FakeAPI:
    def __init__(self, source=2): self.source=source
    def home_assistant_source_user_id(self, reader): return self.source
    def report_notification_events_after_id(self, *, user_id, after_id=0, limit=100):
        rows=[{"id":8,"event_key":"e8","ticker":"PGE","company_name":"PGE","event_date":"2026-09-15",
               "published_at":"2026-09-15T19:00:00","title":"PGE: Wyniki finansowe PSr /2026",
               "url":"https://example.invalid/pge","source":"BANKIER_ESPI","created_at":"x","user_id":user_id}]
        return [x for x in rows if x["id"]>after_id][:limit]

class Tests(unittest.TestCase):
    def db(self):
        c=sqlite3.connect(":memory:"); c.row_factory=sqlite3.Row
        c.executescript("""
        CREATE TABLE auth_users(id INTEGER PRIMARY KEY);
        INSERT INTO auth_users VALUES(2); INSERT INTO auth_users VALUES(3);
        CREATE TABLE calendar_events(id INTEGER PRIMARY KEY,ticker TEXT,company_name TEXT,event_type TEXT,event_date TEXT);
        CREATE TABLE calendar_event_owners(calendar_event_id INTEGER,user_id INTEGER,PRIMARY KEY(calendar_event_id,user_id));
        INSERT INTO calendar_events VALUES(1,'PGE','PGE','RAPORT — WYNIKI','2026-09-15');
        INSERT INTO calendar_event_owners VALUES(1,2);
        CREATE TABLE report_publications(
          id INTEGER PRIMARY KEY AUTOINCREMENT,ticker TEXT NOT NULL,company_name TEXT NOT NULL DEFAULT '',
          event_date TEXT NOT NULL,published_at TEXT NOT NULL,title TEXT NOT NULL DEFAULT '',url TEXT NOT NULL DEFAULT '',
          source TEXT NOT NULL DEFAULT 'BANKIER_ESPI',detected_at TEXT NOT NULL,UNIQUE(ticker,event_date,source));
        INSERT INTO report_publications(ticker,company_name,event_date,published_at,title,url,source,detected_at)
        VALUES('PGE','PGE','2026-09-15','2026-09-15T19:00:00','PGE raport','u','BANKIER_ESPI','x');
        """)
        return c
    def test_event_created_only_for_owner_and_deduplicated(self):
        c=self.db(); item={"ticker":"PGE","event_date":"2026-09-15","source":"BANKIER_ESPI"}
        a=reconcile_report_notification_events(c,publications=[item]); b=reconcile_report_notification_events(c,publications=[item])
        self.assertEqual(a["events_created"],1); self.assertEqual(b["events_created"],0)
        self.assertEqual(len(list_report_notification_events_after_id(c,user_id=2)),1)
        self.assertEqual(len(list_report_notification_events_after_id(c,user_id=3)),0)
    def test_after_id(self):
        c=self.db(); reconcile_report_notification_events(c,publications=[{"ticker":"PGE","event_date":"2026-09-15","source":"BANKIER_ESPI"}])
        row=list_report_notification_events_after_id(c,user_id=2)[0]
        self.assertEqual(list_report_notification_events_after_id(c,user_id=2,after_id=row["id"]),[])
    def test_endpoint_scoped_and_private_fields_absent(self):
        r=home_assistant_report_events(identity=SimpleNamespace(user={"id":4}),api=FakeAPI(),after_id=0,limit=100)
        self.assertEqual(r["foundation"],"HA10a"); self.assertEqual(r["source_user_id"],2); self.assertEqual(r["count"],1)
        self.assertFalse({"user_id","publication_id","buy1","buy2","buy3","notes"}.intersection(r["events"][0]))
    def test_missing_grant(self):
        with self.assertRaises(HTTPException) as ctx:
            home_assistant_report_events(identity=SimpleNamespace(user={"id":4}),api=FakeAPI(None))
        self.assertEqual(ctx.exception.status_code,403)
