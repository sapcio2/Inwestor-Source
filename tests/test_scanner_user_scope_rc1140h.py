import sqlite3, unittest
from app.backend.scanner import scanner_results
from app.database.db import init_schema
from app.database.migrations import _ensure_multi_user_data_ownership
from app.services.scanner import SCAN_PROFILE_WATCHLIST, resolve_scan_universe
class T(unittest.TestCase):
 def setUp(self):
  c=sqlite3.connect(':memory:',check_same_thread=False); c.row_factory=sqlite3.Row; init_schema(c); self.c=c
  for i,u,r in [(1,'webadmin','ADMIN'),(2,'sapcio2','USER')]: c.execute("INSERT OR IGNORE INTO auth_users(id,username,display_name,password_hash,role,enabled,must_change_password,created_at,updated_at,last_login_at) VALUES(?,?,?,?,?,1,0,'','','')",(i,u,u,'x',r))
  _ensure_multi_user_data_ownership(c); c.execute('DELETE FROM user_watchlist_settings'); c.execute('DELETE FROM watchlist'); c.execute('DELETE FROM scanner_results')
  for wid,t in [(10,'AAA'),(11,'BBB')]: c.execute("INSERT INTO watchlist(id,ticker,name,market,currency,enabled) VALUES(?,?,?,'GPW','PLN',1)",(wid,t,t))
  c.execute("INSERT INTO user_watchlist_settings(user_id,watchlist_id,enabled,group_name,fair_value_source,notes) VALUES(1,10,1,'','','')"); c.execute("INSERT INTO user_watchlist_settings(user_id,watchlist_id,enabled,group_name,fair_value_source,notes) VALUES(2,11,1,'','','')")
  for t,s in [('AAA',80),('BBB',70)]: c.execute("INSERT INTO scanner_results(ticker,name,market,currency,provider_ticker,scan_time,price,ema20,ema50,ema200,rsi,macd,macd_signal,atr,volume_ratio,support,resistance,distance_support_pct,upside_resistance_pct,trend,score,scan_signal) VALUES(?,?, 'GPW','PLN',?,'2026-08-16',10,10,10,10,50,0,0,1,1,9,11,1,10,'MIESZANY',?,'OBSERWUJ')",(t,t,t+'.WA',s))
  c.commit()
 def tearDown(self): self.c.close()
 def test_results_scope(self):
  self.assertEqual([x['ticker'] for x in scanner_results(self.c,user_id=1)['items']],['AAA']); self.assertEqual([x['ticker'] for x in scanner_results(self.c,user_id=2)['items']],['BBB'])
 def test_active_watchlist_scope(self):
  self.assertEqual([x['ticker'] for x in resolve_scan_universe(SCAN_PROFILE_WATCHLIST,connection=self.c,user_id=1)],['AAA']); self.assertEqual([x['ticker'] for x in resolve_scan_universe(SCAN_PROFILE_WATCHLIST,connection=self.c,user_id=2)],['BBB'])
