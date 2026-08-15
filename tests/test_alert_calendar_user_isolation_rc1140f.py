import sqlite3, unittest
from app.database.migrations import _ensure_multi_user_data_ownership
from app.services.alerts import list_alerts, acknowledge_alert
from app.services.calendar import save_event

class AlertCalendarIsolationRC1140fTests(unittest.TestCase):
    def setUp(self):
        self.c=sqlite3.connect(':memory:'); self.c.row_factory=sqlite3.Row; self.c.execute('PRAGMA foreign_keys=ON')
        self.c.executescript("""
        CREATE TABLE auth_users(id INTEGER PRIMARY KEY,role TEXT NOT NULL,enabled INTEGER NOT NULL DEFAULT 1);
        INSERT INTO auth_users VALUES(1,'ADMIN',1); INSERT INTO auth_users VALUES(2,'USER',1); INSERT INTO auth_users VALUES(3,'USER',1);
        CREATE TABLE alerts(id INTEGER PRIMARY KEY AUTOINCREMENT,alert_key TEXT NOT NULL UNIQUE,ticker TEXT NOT NULL DEFAULT '',company_name TEXT NOT NULL DEFAULT '',category TEXT NOT NULL,priority INTEGER NOT NULL DEFAULT 5,title TEXT NOT NULL,reason TEXT NOT NULL DEFAULT '',current_value REAL,threshold_value REAL,event_date TEXT NOT NULL DEFAULT '',status TEXT NOT NULL DEFAULT 'NOWY',first_seen TEXT NOT NULL DEFAULT '',last_seen TEXT NOT NULL DEFAULT '',acknowledged_at TEXT NOT NULL DEFAULT '',closed_at TEXT NOT NULL DEFAULT '',source TEXT NOT NULL DEFAULT '');
        CREATE TABLE alert_settings(key TEXT PRIMARY KEY,value REAL NOT NULL);
        CREATE TABLE alert_history(id INTEGER PRIMARY KEY AUTOINCREMENT,alert_key TEXT NOT NULL,event_time TEXT NOT NULL,event_type TEXT NOT NULL,details TEXT NOT NULL DEFAULT '');
        CREATE TABLE calendar_events(id INTEGER PRIMARY KEY AUTOINCREMENT,ticker TEXT NOT NULL DEFAULT '',company_name TEXT NOT NULL DEFAULT '',event_type TEXT NOT NULL,event_date TEXT NOT NULL,payment_date TEXT NOT NULL DEFAULT '',amount_per_share REAL,currency TEXT NOT NULL DEFAULT '',reminder_days INTEGER NOT NULL DEFAULT 3,status TEXT NOT NULL DEFAULT 'PLANOWANE',source TEXT NOT NULL DEFAULT 'RĘCZNIE',notes TEXT NOT NULL DEFAULT '',created_at TEXT NOT NULL,updated_at TEXT NOT NULL);
        INSERT INTO alerts(alert_key,category,title,first_seen,last_seen) VALUES('LEGACY','RYZYKO','Legacy','x','x');
        INSERT INTO calendar_events(ticker,company_name,event_type,event_date,created_at,updated_at) VALUES('AAA','AAA','RAPORT','2026-09-01','x','x');
        """)
        _ensure_multi_user_data_ownership(self.c)
    def tearDown(self): self.c.close()
    def test_legacy_owned_by_admin(self):
        self.assertEqual(self.c.execute('SELECT user_id FROM alert_owners WHERE alert_id=1').fetchone()[0],1)
        self.assertEqual(self.c.execute('SELECT user_id FROM calendar_event_owners WHERE calendar_event_id=1').fetchone()[0],1)
    def test_alert_list_and_ack_are_isolated(self):
        self.c.execute("INSERT INTO alerts(alert_key,category,priority,title,first_seen,last_seen) VALUES('USER:2:X','DANE',1,'X','x','x')")
        aid=self.c.execute('SELECT last_insert_rowid()').fetchone()[0]; self.c.execute('INSERT INTO alert_owners VALUES(?,2)',(aid,)); self.c.commit()
        self.assertEqual([r['alert_key'] for r in list_alerts(self.c,user_id=1)],['LEGACY'])
        self.assertEqual([r['alert_key'] for r in list_alerts(self.c,user_id=2)],['USER:2:X'])
        acknowledge_alert(self.c,aid,user_id=1); self.assertEqual(self.c.execute('SELECT status FROM alerts WHERE id=?',(aid,)).fetchone()[0],'NOWY')
        acknowledge_alert(self.c,aid,user_id=2); self.assertEqual(self.c.execute('SELECT status FROM alerts WHERE id=?',(aid,)).fetchone()[0],'POTWIERDZONY')
    def test_calendar_owner(self):
        data={'ticker':'BBB','company_name':'BBB','event_type':'RAPORT','event_date':'2026-10-01'}
        eid=save_event(self.c,data,user_id=2)
        self.assertEqual(self.c.execute('SELECT user_id FROM calendar_event_owners WHERE calendar_event_id=?',(eid,)).fetchone()[0],2)
        with self.assertRaises(ValueError): save_event(self.c,{**data,'event_date':'2026-10-02'},event_id=eid,user_id=3)
        save_event(self.c,{**data,'event_date':'2026-10-03'},event_id=eid,user_id=2)
        self.assertEqual(self.c.execute('SELECT event_date FROM calendar_events WHERE id=?',(eid,)).fetchone()[0],'2026-10-03')

if __name__=='__main__': unittest.main()
