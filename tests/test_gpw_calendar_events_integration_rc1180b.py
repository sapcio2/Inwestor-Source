import sqlite3
import unittest
from app.database.migrations import _ensure_multi_user_data_ownership
from app.services.events_center import sync_gpw_financial_calendar

class GPWCalendarEventsIntegrationRC1180bTests(unittest.TestCase):
    def setUp(self):
        self.conn = sqlite3.connect(":memory:")
        self.conn.row_factory = sqlite3.Row
        self.conn.executescript("""
        CREATE TABLE auth_users(id INTEGER PRIMARY KEY,username TEXT,role TEXT,enabled INTEGER DEFAULT 1);
        INSERT INTO auth_users VALUES(1,'admin','ADMIN',1);
        INSERT INTO auth_users VALUES(2,'user','USER',1);
        CREATE TABLE calendar_events(
            id INTEGER PRIMARY KEY AUTOINCREMENT,ticker TEXT NOT NULL DEFAULT '',company_name TEXT NOT NULL DEFAULT '',
            event_type TEXT NOT NULL,event_date TEXT NOT NULL,payment_date TEXT NOT NULL DEFAULT '',amount_per_share REAL,
            currency TEXT NOT NULL DEFAULT '',reminder_days INTEGER NOT NULL DEFAULT 3,status TEXT NOT NULL DEFAULT 'PLANOWANE',
            source TEXT NOT NULL DEFAULT 'RĘCZNIE',notes TEXT NOT NULL DEFAULT '',created_at TEXT NOT NULL,updated_at TEXT NOT NULL
        );
        """)
        _ensure_multi_user_data_ownership(self.conn)
        self.tracked = [
            {"ticker":"GPP","name":"Grupa Pracuj","market":"GPW","provider_ticker":"GPP.WA"},
            {"ticker":"DNP","name":"Dino","market":"GPW","provider_ticker":"DNP.WA"},
            {"ticker":"NVDA","name":"Nvidia","market":"USA","provider_ticker":"NVDA"},
        ]
        self.rows = [
            {"ticker":"GPP","company_name":"Grupa Pracuj SA","event_date":"2099-08-27","event_type":"RAPORT — WYNIKI","report_type":"Raport półroczny","source":"STREFA_INWESTOROW"},
            {"ticker":"DNP","company_name":"Dino Polska SA","event_date":"2099-08-20","event_type":"RAPORT — WYNIKI","report_type":"Raport półroczny","source":"STREFA_INWESTOROW"},
            {"ticker":"NVDA","company_name":"Nvidia","event_date":"2099-08-26","event_type":"RAPORT — WYNIKI","report_type":"Quarterly","source":"STREFA_INWESTOROW"},
        ]

    def test_missing_gpw_reports_are_inserted(self):
        result = sync_gpw_financial_calendar(self.conn, self.tracked, calendar_rows=self.rows)
        self.assertEqual(result["inserted"], 2)
        self.assertEqual(self.conn.execute("SELECT COUNT(*) FROM calendar_events WHERE ticker='NVDA'").fetchone()[0], 0)
        owner = self.conn.execute("SELECT o.user_id FROM calendar_event_owners o JOIN calendar_events e ON e.id=o.calendar_event_id WHERE e.ticker='GPP'").fetchone()
        self.assertEqual(owner["user_id"], 1)

    def test_exact_yfinance_event_is_promoted_without_duplicate(self):
        self.conn.execute("INSERT INTO calendar_events(ticker,company_name,event_type,event_date,reminder_days,status,source,notes,created_at,updated_at) VALUES('DNP','Dino','RAPORT — WYNIKI','2099-08-20',7,'PLANOWANE','YFINANCE','x','x','x')")
        self.conn.commit()
        original_id = self.conn.execute("SELECT id FROM calendar_events WHERE ticker='DNP'").fetchone()["id"]
        result = sync_gpw_financial_calendar(self.conn, self.tracked, calendar_rows=self.rows)
        rows = self.conn.execute("SELECT id,event_date,source,notes FROM calendar_events WHERE ticker='DNP'").fetchall()
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["id"], original_id)
        self.assertEqual(rows[0]["event_date"], "2099-08-20")
        self.assertEqual(rows[0]["source"], "STREFA_INWESTOROW")
        self.assertIn("Strefa Inwestorów", rows[0]["notes"])
        self.assertGreaterEqual(result["exact_existing"], 1)

    def test_different_yfinance_planned_date_is_promoted_to_gpw_calendar(self):
        self.conn.execute("INSERT INTO calendar_events(ticker,company_name,event_type,event_date,reminder_days,status,source,notes,created_at,updated_at) VALUES('GPP','Grupa Pracuj','RAPORT — WYNIKI','2099-08-25',7,'PLANOWANE','YFINANCE','x','x','x')")
        self.conn.commit()
        original_id = self.conn.execute("SELECT id FROM calendar_events WHERE ticker='GPP'").fetchone()["id"]
        result = sync_gpw_financial_calendar(self.conn, self.tracked, calendar_rows=self.rows)
        rows = self.conn.execute("SELECT id,event_date,source,notes FROM calendar_events WHERE ticker='GPP'").fetchall()
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["id"], original_id)
        self.assertEqual(rows[0]["event_date"], "2099-08-27")
        self.assertEqual(rows[0]["source"], "STREFA_INWESTOROW")
        self.assertIn("Strefa Inwestorów", rows[0]["notes"])
        self.assertGreaterEqual(result["existing_planned"], 1)

if __name__ == "__main__": unittest.main()
