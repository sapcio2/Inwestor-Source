import sqlite3
import unittest
from app.services.gpw_report_publication import reconcile_report_notification_events

class ReportSyncFix1Tests(unittest.TestCase):
    def setUp(self):
        self.c=sqlite3.connect(':memory:')
        self.c.executescript('''
        CREATE TABLE auth_users(id INTEGER PRIMARY KEY);
        INSERT INTO auth_users VALUES(1),(2),(3);
        CREATE TABLE calendar_events(id INTEGER PRIMARY KEY,ticker TEXT,event_date TEXT,event_type TEXT);
        CREATE TABLE calendar_event_owners(calendar_event_id INTEGER,user_id INTEGER);
        INSERT INTO calendar_events VALUES(1,'MDV','2026-10-01','RAPORT');
        INSERT INTO calendar_event_owners VALUES(1,1);
        CREATE TABLE watchlist(id INTEGER PRIMARY KEY,ticker TEXT,market TEXT);
        CREATE TABLE user_watchlist_settings(user_id INTEGER,watchlist_id INTEGER,enabled INTEGER);
        INSERT INTO watchlist VALUES(1,'CMP','GPW'),(2,'MDV','GPW');
        INSERT INTO user_watchlist_settings VALUES(2,1,1),(3,2,0);
        CREATE TABLE report_publications(id INTEGER PRIMARY KEY,ticker TEXT,company_name TEXT,event_date TEXT,published_at TEXT,title TEXT,url TEXT,source TEXT,detected_at TEXT,UNIQUE(ticker,event_date,source));
        INSERT INTO report_publications VALUES(10,'MDV','Modivo','2026-10-02','2026-10-02T10:00:00','MDV report','u','BANKIER_ESPI','x');
        INSERT INTO report_publications VALUES(11,'CMP','Comp','2026-09-28','2026-09-28T10:00:00','CMP report','v','BANKIER_ESPI','x');
        ''')
    def test_shifted_calendar_date_and_no_duplicate(self):
        item=[{'ticker':'MDV','event_date':'2026-10-02'}]
        a=reconcile_report_notification_events(self.c,publications=item)
        b=reconcile_report_notification_events(self.c,publications=item)
        self.assertEqual(a['events_created'],1)
        self.assertEqual(b['events_created'],0)
        self.assertEqual(self.c.execute('SELECT user_id FROM report_notification_events').fetchall(),[(1,)])
    def test_watchlist_ownership_and_disabled_isolation(self):
        items=[{'ticker':'CMP','event_date':'2026-09-28'},{'ticker':'MDV','event_date':'2026-10-02'}]
        result=reconcile_report_notification_events(self.c,publications=items)
        self.assertEqual(result['events_created'],2)
        self.assertEqual(set(self.c.execute('SELECT user_id,ticker FROM report_notification_events').fetchall()),{(1,'MDV'),(2,'CMP')})
