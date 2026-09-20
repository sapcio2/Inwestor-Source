import sqlite3,unittest
from app.backend.system_alert_history import *
class T(unittest.TestCase):
 def db(self):
  c=sqlite3.connect(":memory:"); c.executescript("CREATE TABLE system_alert_state(user_id INTEGER PRIMARY KEY,overall TEXT,fingerprint TEXT,alerts_json TEXT,observed_at TEXT,updated_at TEXT); CREATE TABLE system_alert_events(id INTEGER PRIMARY KEY AUTOINCREMENT,user_id INTEGER,event_key TEXT UNIQUE,from_overall TEXT,to_overall TEXT,from_fingerprint TEXT,to_fingerprint TEXT,from_alerts_json TEXT,to_alerts_json TEXT,created_at TEXT);"); return c
 def a(self,o="WARNING",code="A"): return {"overall":o,"alerts":[] if o=="OK" else [{"code":code,"severity":o,"scope":"USA","message":"test"}]}
 def test_baseline(self):
  c=self.db(); self.assertTrue(reconcile_system_alert_history(c,user_id=1,assessment=self.a())["baseline"]); self.assertEqual(list_system_alert_events_after_id(c,user_id=1),[])
 def test_dedup(self):
  c=self.db(); reconcile_system_alert_history(c,user_id=1,assessment=self.a()); reconcile_system_alert_history(c,user_id=1,assessment=self.a()); self.assertEqual(list_system_alert_events_after_id(c,user_id=1),[])
 def test_transition(self):
  c=self.db(); reconcile_system_alert_history(c,user_id=1,assessment=self.a()); reconcile_system_alert_history(c,user_id=1,assessment=self.a("OK")); self.assertEqual(len(list_system_alert_events_after_id(c,user_id=1)),1)
 def test_same_level_change(self):
  c=self.db(); reconcile_system_alert_history(c,user_id=1,assessment=self.a(code="A")); reconcile_system_alert_history(c,user_id=1,assessment=self.a(code="B")); self.assertEqual(len(list_system_alert_events_after_id(c,user_id=1)),1)
