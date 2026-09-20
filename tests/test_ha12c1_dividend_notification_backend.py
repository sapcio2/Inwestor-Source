from __future__ import annotations
from datetime import date
import sqlite3, unittest
from types import SimpleNamespace
from fastapi import HTTPException
from app.services.dividend_notification_events import reconcile_dividend_notification_events,list_dividend_notification_events_after_id
from app.backend.routes.home_assistant import home_assistant_dividend_events
class Tests(unittest.TestCase):
    def db(self):
        c=sqlite3.connect(":memory:"); c.row_factory=sqlite3.Row
        c.executescript("""CREATE TABLE auth_users(id INTEGER PRIMARY KEY); INSERT INTO auth_users VALUES(2); INSERT INTO auth_users VALUES(3); CREATE TABLE calendar_events(id INTEGER PRIMARY KEY,ticker TEXT,company_name TEXT,event_type TEXT,event_date TEXT,payment_date TEXT,amount_per_share REAL,currency TEXT,status TEXT,source TEXT,notes TEXT); INSERT INTO calendar_events VALUES(1,'EAH','Esotiq Henderson','DYWIDENDA — PRAWO','2026-09-25','2026-12-17',3.0,'PLN','PLANOWANE','BANKIER',''); CREATE TABLE dividend_notification_events(id INTEGER PRIMARY KEY AUTOINCREMENT,event_key TEXT NOT NULL UNIQUE,user_id INTEGER NOT NULL,event_type TEXT NOT NULL,ticker TEXT NOT NULL,company_name TEXT NOT NULL DEFAULT '',event_date TEXT NOT NULL,payment_date TEXT NOT NULL DEFAULT '',amount_per_share REAL,dividend_yield REAL,currency TEXT NOT NULL DEFAULT '',account_type TEXT NOT NULL DEFAULT '',shares REAL,expected_gross REAL,days_until INTEGER NOT NULL,created_at TEXT NOT NULL);""")
        return c
    def positions(self): return [{"ticker":"EAH","market":"GPW","shares":500,"account_number":"IKE-SECRET","account_type":"IKE","name":"Esotiq Henderson"},{"ticker":"EAH","market":"GPW","shares":880,"account_number":"REG-SECRET","account_type":"ZWYKŁY","name":"Esotiq Henderson"}]
    def test_dedup_and_accounts(self):
        c=self.db(); a=reconcile_dividend_notification_events(c,user_id=2,today=date(2026,9,20),positions=self.positions()); b=reconcile_dividend_notification_events(c,user_id=2,today=date(2026,9,20),positions=self.positions())
        self.assertEqual(a["events_created"],2); self.assertEqual(b["events_created"],0); rows=list_dividend_notification_events_after_id(c,user_id=2); self.assertEqual({x["expected_gross"] for x in rows},{1500.0,2640.0})
    def test_window_and_user_isolation(self):
        c=self.db(); r=reconcile_dividend_notification_events(c,user_id=2,today=date(2026,9,1),positions=self.positions()); self.assertEqual(r["events_created"],0); self.assertEqual(list_dividend_notification_events_after_id(c,user_id=3),[])
    def test_after_id(self):
        c=self.db(); reconcile_dividend_notification_events(c,user_id=2,today=date(2026,9,20),positions=self.positions()); rows=list_dividend_notification_events_after_id(c,user_id=2); self.assertEqual(len(list_dividend_notification_events_after_id(c,user_id=2,after_id=rows[0]["id"])),1)
    def test_endpoint_projection(self):
        class API:
            def home_assistant_source_user_id(self,x): return 2
            def dividend_notification_reconcile(self,**kw): return {"events_created":0}
            def dividend_notification_events_after_id(self,**kw): return [{"id":9,"event_key":"k","user_id":2,"event_type":"RIGHTS_UPCOMING","ticker":"EAH","company_name":"Esotiq Henderson","event_date":"2026-09-25","payment_date":"2026-12-17","amount_per_share":3.0,"dividend_yield":8.0,"currency":"PLN","account_type":"IKE","shares":500,"expected_gross":1500,"days_until":5,"created_at":"x","account_number":"SECRET"}]
        r=home_assistant_dividend_events(identity=SimpleNamespace(user={"id":4}),api=API()); self.assertEqual(r["foundation"],"HA12c.1"); self.assertNotIn("account_number",r["events"][0]); self.assertNotIn("user_id",r["events"][0])
    def test_missing_grant(self):
        class API:
            def home_assistant_source_user_id(self,x): return None
        with self.assertRaises(HTTPException) as ctx: home_assistant_dividend_events(identity=SimpleNamespace(user={"id":4}),api=API())
        self.assertEqual(ctx.exception.status_code,403)
if __name__=='__main__': unittest.main()
