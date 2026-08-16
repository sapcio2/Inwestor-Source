import sqlite3
import unittest
from pathlib import Path
from app.backend.scanner import scanner_results

class ScannerRunOwnershipRC1140hFix3Tests(unittest.TestCase):
    def make_conn(self):
        c=sqlite3.connect(':memory:'); c.row_factory=sqlite3.Row
        c.executescript('''
        CREATE TABLE watchlist(id INTEGER PRIMARY KEY, ticker TEXT, name TEXT, market TEXT, currency TEXT);
        CREATE TABLE user_watchlist_settings(watchlist_id INTEGER,user_id INTEGER,enabled INTEGER,PRIMARY KEY(watchlist_id,user_id));
        CREATE TABLE scanner_results(
          ticker TEXT,name TEXT,market TEXT,currency TEXT,provider_ticker TEXT,scan_time TEXT,
          price REAL,ema20 REAL,ema50 REAL,ema200 REAL,rsi REAL,macd REAL,macd_signal REAL,atr REAL,
          volume_ratio REAL,support REAL,resistance REAL,distance_support_pct REAL,upside_resistance_pct REAL,
          trend TEXT,score REAL,scan_signal TEXT,PRIMARY KEY(market,ticker));
        CREATE TABLE scanner_runs(id INTEGER PRIMARY KEY AUTOINCREMENT,scan_time TEXT NOT NULL,period TEXT,instrument_count INTEGER,success_count INTEGER,failed_count INTEGER);
        CREATE TABLE scanner_run_owners(scanner_run_id INTEGER NOT NULL,user_id INTEGER NOT NULL,PRIMARY KEY(scanner_run_id,user_id));
        ''')
        c.execute("INSERT INTO watchlist VALUES(1,'PZU','PZU','GPW','PLN')")
        c.executemany("INSERT INTO user_watchlist_settings VALUES(1,?,1)",[(1,),(2,)])
        c.execute("INSERT INTO scanner_results VALUES('PZU','PZU','GPW','PLN','PZU.WA','2026-08-16T09:45:26',1,1,1,1,50,0,0,1,1,1,1,1,1,'MIESZANY',50,'OBSERWUJ')")
        return c
    def add_run(self,c,user_id,when):
        cur=c.execute("INSERT INTO scanner_runs(scan_time,period,instrument_count,success_count,failed_count) VALUES(?, '1y',1,1,0)",(when,))
        c.execute("INSERT INTO scanner_run_owners(scanner_run_id,user_id) VALUES(?,?)",(cur.lastrowid,user_id)); c.commit()
    def test_users_have_independent_last_scan_time(self):
        c=self.make_conn(); self.add_run(c,1,'2026-08-16T09:00:00')
        self.assertEqual(scanner_results(c,user_id=1)['latest_scan_time'],'2026-08-16T09:00:00')
        self.assertEqual(scanner_results(c,user_id=2)['latest_scan_time'],'')
        self.add_run(c,2,'2026-08-16T09:45:26')
        self.assertEqual(scanner_results(c,user_id=1)['latest_scan_time'],'2026-08-16T09:00:00')
        self.assertEqual(scanner_results(c,user_id=2)['latest_scan_time'],'2026-08-16T09:45:26')
        self.add_run(c,1,'2026-08-16T10:15:00')
        self.assertEqual(scanner_results(c,user_id=1)['latest_scan_time'],'2026-08-16T10:15:00')
        self.assertEqual(scanner_results(c,user_id=2)['latest_scan_time'],'2026-08-16T09:45:26')
    def test_legacy_call_keeps_cache_timestamp(self):
        c=self.make_conn()
        self.assertEqual(scanner_results(c,user_id=None)['latest_scan_time'],'2026-08-16T09:45:26')
    def test_source_records_run_owner_and_does_not_duplicate_results(self):
        src=Path('app/services/scanner.py').read_text(encoding='utf-8')
        self.assertIn('scanner_run_owners(scanner_run_id,user_id)',src)
        self.assertIn('run_cursor.lastrowid',src)
        self.assertNotIn('scanner_result_owners',src)
