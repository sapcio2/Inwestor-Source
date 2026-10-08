from __future__ import annotations
import sqlite3
import unittest
from unittest.mock import patch
from app.services.events_center import refresh_ticker_events
from app.services.report_center import build_report_center

class ReportCalendarFix2Tests(unittest.TestCase):
    def test_gpw_does_not_import_yahoo_earnings_but_keeps_dividend(self):
        conn = sqlite3.connect(':memory:'); conn.row_factory=sqlite3.Row
        calls=[]
        def fake_upsert(_conn, **kw):
            calls.append(kw)
            return 1
        class Stock:
            calendar={'Earnings Date':'2099-10-01','Ex-Dividend Date':'2099-10-02'}
            dividends=None
        with patch('app.services.events_center.yf.Ticker',return_value=Stock()),patch('app.services.events_center.upsert_event',side_effect=fake_upsert):
            result=refresh_ticker_events(conn,{'ticker':'DVL','provider_ticker':'DVL.WA','name':'Develia','market':'GPW'})
        self.assertEqual(result['events'],1)
        self.assertEqual([c['event_type'] for c in calls],['DYWIDENDA — ODCIĘCIE'])

    def test_usa_keeps_yahoo_earnings(self):
        conn=sqlite3.connect(':memory:'); calls=[]
        class Stock:
            calendar={'Earnings Date':'2099-10-01'}
            dividends=None
        with patch('app.services.events_center.yf.Ticker',return_value=Stock()),patch('app.services.events_center.upsert_event',side_effect=lambda c,**kw:calls.append(kw)):
            refresh_ticker_events(conn,{'ticker':'NKE','provider_ticker':'NKE','name':'Nike','market':'USA'})
        self.assertEqual([x['event_type'] for x in calls],['RAPORT — WYNIKI'])

    def test_existing_gpw_yahoo_earnings_hidden_in_report_center(self):
        conn=sqlite3.connect(':memory:'); conn.row_factory=sqlite3.Row
        conn.executescript('''
        CREATE TABLE instruments(ticker TEXT,market TEXT);
        INSERT INTO instruments VALUES('DVL','GPW'),('NKE','USA');
        CREATE TABLE calendar_events(id INTEGER PRIMARY KEY,ticker TEXT,company_name TEXT,event_type TEXT,event_date TEXT,status TEXT,source TEXT,notes TEXT);
        CREATE TABLE calendar_event_owners(calendar_event_id INTEGER,user_id INTEGER);
        INSERT INTO calendar_events VALUES(1,'DVL','Develia','RAPORT — WYNIKI','2099-10-01','PLANOWANE','YFINANCE','');
        INSERT INTO calendar_events VALUES(2,'NKE','Nike','RAPORT — WYNIKI','2099-10-01','PLANOWANE','YFINANCE','');
        INSERT INTO calendar_event_owners VALUES(1,1),(2,1);
        ''')
        payload=build_report_center(conn,user_id=1,watchlist_tickers={'DVL','NKE'})
        self.assertNotIn('DVL',[x['ticker'] for x in payload['items']])
        self.assertIn('NKE',[x['ticker'] for x in payload['items']])
        self.assertEqual(conn.execute('SELECT COUNT(*) FROM calendar_events').fetchone()[0],2)

if __name__=='__main__': unittest.main()
