from __future__ import annotations
import sqlite3
import unittest
from pathlib import Path
from app.services.report_center import build_report_center

class HA10ReportFlowFix1Tests(unittest.TestCase):
    def db(self):
        c=sqlite3.connect(":memory:"); c.row_factory=sqlite3.Row
        c.executescript("""
        CREATE TABLE calendar_events(id INTEGER PRIMARY KEY,ticker TEXT,company_name TEXT,event_type TEXT,event_date TEXT,status TEXT,source TEXT,notes TEXT);
        CREATE TABLE calendar_event_owners(calendar_event_id INTEGER,user_id INTEGER);
        CREATE TABLE report_publications(id INTEGER PRIMARY KEY,ticker TEXT,company_name TEXT,event_date TEXT,published_at TEXT,title TEXT,url TEXT,source TEXT,detected_at TEXT,UNIQUE(ticker,event_date,source));
        CREATE TABLE financial_statements(id INTEGER PRIMARY KEY,market TEXT,ticker TEXT,period_end TEXT,period_type TEXT,fiscal_year INTEGER,fiscal_quarter INTEGER,currency TEXT,revenue REAL,ebitda REAL,ebit REAL,net_income REAL,eps REAL,operating_cash_flow REAL,free_cash_flow REAL,source TEXT,reported_at TEXT);
        """)
        return c
    def test_publication_is_visible_without_financial_statement(self):
        c=self.db()
        c.execute("INSERT INTO calendar_events VALUES(1,'ALE','Allegro.eu S.A.','RAPORT — WYNIKI','2099-09-17','PLANOWANE','STREFA_INWESTOROW','')")
        c.execute("INSERT INTO calendar_event_owners VALUES(1,1)")
        c.execute("INSERT INTO report_publications VALUES(1,'ALE','Allegro.eu S.A.','2099-09-17','2099-09-17T08:03:00','ALLEGRO: Wyniki','','BANKIER_ESPI','2099-09-17T08:05:00+00:00')")
        payload=build_report_center(c,user_id=1,watchlist_tickers={'ALE'})
        item=payload['items'][0]
        self.assertTrue(item['has_publication'])
        self.assertFalse(item['has_financial_statement'])
        self.assertEqual(item['status'],'RAPORT OPUBLIKOWANY')
        self.assertEqual(item['publication_source'],'BANKIER_ESPI')
    def test_strefa_future_date_suppresses_competing_yfinance_future_date(self):
        c=self.db()
        c.execute("INSERT INTO calendar_events VALUES(1,'PGE','PGE','RAPORT — WYNIKI','2099-09-18','PLANOWANE','YFINANCE','')")
        c.execute("INSERT INTO calendar_events VALUES(2,'PGE','PGE SA','RAPORT — WYNIKI','2099-11-24','PLANOWANE','STREFA_INWESTOROW','')")
        c.executemany("INSERT INTO calendar_event_owners VALUES(?,1)",[(1,),(2,)])
        payload=build_report_center(c,user_id=1,watchlist_tickers={'PGE'})
        dates=[x['event_date'] for x in payload['items'] if x['ticker']=='PGE']
        self.assertNotIn('2099-09-18',dates)
        self.assertIn('2099-11-24',dates)
    def test_dashboard_contract_uses_publication_state(self):
        text=(Path(__file__).parents[1]/'app/frontend/app.js').read_text(encoding='utf-8')
        self.assertIn('item?.missing_date || item?.has_publication',text)
        self.assertIn('!item?.has_publication && String(item?.event_date',text)
        self.assertIn('raport opublikowany',text)

if __name__=='__main__': unittest.main()
