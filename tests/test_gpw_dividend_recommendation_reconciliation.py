import sqlite3
import unittest
from datetime import date, timedelta
from app.services.events_center import sync_gpw_dividend_calendar

SCHEMA = "CREATE TABLE calendar_events(id INTEGER PRIMARY KEY AUTOINCREMENT,ticker TEXT,company_name TEXT,event_type TEXT,event_date TEXT,payment_date TEXT,amount_per_share REAL,currency TEXT,reminder_days INTEGER DEFAULT 7,status TEXT DEFAULT 'PLANOWANE',source TEXT,notes TEXT,created_at TEXT DEFAULT CURRENT_TIMESTAMP,updated_at TEXT DEFAULT CURRENT_TIMESTAMP);"

class T(unittest.TestCase):
    def db(self):
        c=sqlite3.connect(":memory:"); c.row_factory=sqlite3.Row; c.executescript(SCHEMA); return c
    def seed(self,c,name,right,pay,amount=1.1):
        note="Źródło: Bankier — kalendarz dywidend GPW."
        for typ,day in [("DYWIDENDA — PRAWO",right),("DYWIDENDA — WYPŁATA",pay)]:
            c.execute("INSERT INTO calendar_events(ticker,company_name,event_type,event_date,payment_date,amount_per_share,currency,status,source,notes) VALUES('AMBRA',?,?,?,?,?,'PLN','PLANOWANE','BANKIER',?)",(name,typ,day,pay,amount,note))
        c.commit()
    def row(self,name="AMBRA (Projekt)",right=None,pay=None,amount=1.1):
        today = date.today()
        right = right or (today + timedelta(days=30)).isoformat()
        pay = pay or (today + timedelta(days=45)).isoformat()
        return {"ticker":"AMBRA","company_name":name,"last_buy_with_right":right,"payment_date":pay,"amount_per_share":amount,"currency":"PLN","status":"PROPONOWANA"}
    def test_project_replaces_orientational_pair(self):
        c=self.db(); self.seed(c,"AMBRA (Rekomendacja, daty orinetacyjne)","2026-12-10","2027-03-14")
        r=sync_gpw_dividend_calendar(c,[{"ticker":"AMBRA","name":"AMBRA (Projekt)","market":"GPW"}],dividend_rows=[self.row()])
        rows=c.execute("SELECT * FROM calendar_events").fetchall()
        self.assertEqual(2,len(rows)); self.assertEqual(2,r["reconciled"]); self.assertTrue(all("Projekt" in x["company_name"] for x in rows))
    def test_distinct_real_dividend_survives(self):
        c=self.db(); self.seed(c,"AMBRA (Dywidenda specjalna)","2026-09-30","2026-10-10",0.5)
        sync_gpw_dividend_calendar(c,[{"ticker":"AMBRA","name":"AMBRA (Projekt)","market":"GPW"}],dividend_rows=[self.row()])
        self.assertEqual(4,c.execute("SELECT COUNT(*) FROM calendar_events").fetchone()[0])
    def test_orientational_row_does_not_delete_itself(self):
        c=self.db(); name="AMBRA (Rekomendacja, daty orinetacyjne)"; self.seed(c,name,"2026-12-10","2027-03-14")
        r=sync_gpw_dividend_calendar(c,[{"ticker":"AMBRA","name":name,"market":"GPW"}],dividend_rows=[self.row(name,"2026-12-10","2027-03-14")])
        self.assertEqual(0,r["reconciled"]); self.assertEqual(2,c.execute("SELECT COUNT(*) FROM calendar_events").fetchone()[0])
    def test_same_payload_project_then_orientational_is_order_independent(self):
        c=self.db(); precise=self.row(); old=self.row("AMBRA (Rekomendacja, daty orinetacyjne)","2026-12-10","2027-03-14")
        r=sync_gpw_dividend_calendar(c,[{"ticker":"AMBRA","name":"AMBRA (Projekt)","market":"GPW"}],dividend_rows=[precise,old])
        rows=c.execute("SELECT * FROM calendar_events ORDER BY id").fetchall()
        self.assertEqual(2,len(rows)); self.assertEqual(1,r["suppressed_orientational"])

    def test_same_payload_orientational_then_project_is_order_independent(self):
        c=self.db(); precise=self.row(); old=self.row("AMBRA (Rekomendacja, daty orinetacyjne)","2026-12-10","2027-03-14")
        r=sync_gpw_dividend_calendar(c,[{"ticker":"AMBRA","name":"AMBRA (Projekt)","market":"GPW"}],dividend_rows=[old,precise])
        rows=c.execute("SELECT * FROM calendar_events ORDER BY id").fetchall()
        self.assertEqual(2,len(rows)); self.assertEqual(1,r["suppressed_orientational"])

    def test_different_amount_orientational_row_is_preserved(self):
        c=self.db(); precise=self.row(); special=self.row("AMBRA (Dywidenda specjalna, daty orientacyjne)","2026-12-10","2027-03-14",0.5)
        r=sync_gpw_dividend_calendar(c,[{"ticker":"AMBRA","name":"AMBRA (Projekt)","market":"GPW"}],dividend_rows=[precise,special])
        self.assertEqual(0,r["suppressed_orientational"]); self.assertEqual(4,c.execute("SELECT COUNT(*) FROM calendar_events").fetchone()[0])
