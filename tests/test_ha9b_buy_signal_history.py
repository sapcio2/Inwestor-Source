import sqlite3
import unittest

from app.backend.buy_signal_history import reconcile_buy_signal_history, list_buy_signal_events
from app.database.migrations import migrate, TARGET_SCHEMA_VERSION


def db():
    c=sqlite3.connect(':memory:'); c.row_factory=sqlite3.Row; c.execute('PRAGMA foreign_keys=ON')
    c.executescript('''
    CREATE TABLE auth_users(id INTEGER PRIMARY KEY,username TEXT,display_name TEXT DEFAULT '',password_hash TEXT,role TEXT,enabled INTEGER DEFAULT 1,must_change_password INTEGER DEFAULT 0,created_at TEXT,updated_at TEXT,last_login_at TEXT DEFAULT '');
    INSERT INTO auth_users VALUES(1,'u','','x','USER',1,0,'','', '');
    CREATE TABLE watchlist(id INTEGER PRIMARY KEY,ticker TEXT,name TEXT,market TEXT,currency TEXT,buy1 REAL,buy2 REAL,buy3 REAL,stop_loss REAL,take_profit REAL,target_weight REAL,notes TEXT,enabled INTEGER,group_name TEXT,fair_value REAL,fair_value_source TEXT,sector TEXT,index_name TEXT);
    INSERT INTO watchlist VALUES(1,'AAA','A','GPW','PLN',NULL,NULL,NULL,NULL,NULL,NULL,'',1,'',NULL,'','','');
    CREATE TABLE user_watchlist_settings(user_id INTEGER,watchlist_id INTEGER,enabled INTEGER,group_name TEXT,buy1 REAL,buy2 REAL,buy3 REAL,fair_value REAL,fair_value_source TEXT,stop_loss REAL,take_profit REAL,target_weight REAL,notes TEXT,PRIMARY KEY(user_id,watchlist_id));
    INSERT INTO user_watchlist_settings VALUES(1,1,1,'',100,90,80,NULL,'',70,130,NULL,'');
    CREATE TABLE quotes(ticker TEXT PRIMARY KEY,provider_ticker TEXT,quote_time TEXT,price REAL,currency TEXT,source TEXT);
    INSERT INTO quotes VALUES('AAA','','2026-09-13T10:00:00',95,'PLN','test');
    ''')
    c.execute('CREATE TABLE schema_migrations(version INTEGER PRIMARY KEY,applied_at TEXT NOT NULL,description TEXT NOT NULL DEFAULT "")')
    c.execute('INSERT INTO schema_migrations VALUES(408,"","baseline")'); c.commit(); migrate(c); return c

class HA9bTests(unittest.TestCase):
    def test_structural_bootstrap_keeps_schema_408(self):
        c=db(); self.assertEqual(TARGET_SCHEMA_VERSION,408)
        self.assertTrue(c.execute("SELECT 1 FROM sqlite_master WHERE name='buy_signal_state'").fetchone())
        self.assertTrue(c.execute("SELECT 1 FROM sqlite_master WHERE name='buy_signal_events'").fetchone())

    def test_minimal_database_without_watchlist_tables_is_safe_noop(self):
        c = sqlite3.connect(':memory:')
        c.row_factory = sqlite3.Row
        result = reconcile_buy_signal_history(c)
        self.assertEqual(
            result,
            {"observed": 0, "baselines": 0, "events_created": 0, "unchanged": 0},
        )

    def test_first_observation_is_baseline_without_event(self):
        c=db(); r=reconcile_buy_signal_history(c,user_id=1)
        self.assertEqual(r['baselines'],1); self.assertEqual(r['events_created'],0)
        self.assertEqual(c.execute('SELECT signal FROM buy_signal_state').fetchone()[0],'KUP 1')
        self.assertEqual(list_buy_signal_events(c,user_id=1),[])

    def test_history_uses_only_canonical_ha9_purchase_states(self):
        c=db()

        # Within 3% above KUP1 used to become BLISKO ZAKUPU; HA9 must say CZEKAJ.
        c.execute("UPDATE quotes SET price=102,quote_time='2026-09-13T10:05:00' WHERE ticker='AAA'")
        c.commit()
        reconcile_buy_signal_history(c,user_id=1)
        self.assertEqual(c.execute('SELECT signal FROM buy_signal_state').fetchone()[0],'CZEKAJ')

        # Stop-loss/take-profit states are not HA9 purchase states.
        c.execute("UPDATE quotes SET price=65,quote_time='2026-09-13T10:10:00' WHERE ticker='AAA'")
        c.commit()
        r=reconcile_buy_signal_history(c,user_id=1)
        self.assertEqual(r['events_created'],1)
        event=list_buy_signal_events(c,user_id=1)[0]
        self.assertEqual((event['from_signal'],event['to_signal']),('CZEKAJ','KUP 3'))

    def test_missing_quote_does_not_create_false_transition(self):
        c=db()
        reconcile_buy_signal_history(c,user_id=1)
        before=c.execute('SELECT signal FROM buy_signal_state').fetchone()[0]
        c.execute("UPDATE quotes SET price=0,quote_time='2026-09-13T10:20:00' WHERE ticker='AAA'")
        c.commit()
        r=reconcile_buy_signal_history(c,user_id=1)
        after=c.execute('SELECT signal FROM buy_signal_state').fetchone()[0]
        self.assertEqual(r['observed'],0)
        self.assertEqual(r['events_created'],0)
        self.assertEqual(after,before)
        self.assertEqual(list_buy_signal_events(c,user_id=1),[])

    def test_transition_is_persisted_once_and_restart_safe(self):
        c=db(); reconcile_buy_signal_history(c,user_id=1)
        c.execute("UPDATE quotes SET price=85,quote_time='2026-09-13T10:15:00' WHERE ticker='AAA'"); c.commit()
        r=reconcile_buy_signal_history(c,user_id=1); self.assertEqual(r['events_created'],1)
        events=list_buy_signal_events(c,user_id=1); self.assertEqual(len(events),1)
        self.assertEqual((events[0]['from_signal'],events[0]['to_signal']),('KUP 1','KUP 2'))
        r2=reconcile_buy_signal_history(c,user_id=1); self.assertEqual(r2['events_created'],0)
        self.assertEqual(len(list_buy_signal_events(c,user_id=1)),1)

    def test_user_isolation(self):
        c=db(); c.execute("INSERT INTO auth_users VALUES(2,'u2','','x','USER',1,0,'','', '')")
        c.execute("INSERT INTO user_watchlist_settings VALUES(2,1,1,'',110,100,90,NULL,'',70,130,NULL,'')"); c.commit()
        reconcile_buy_signal_history(c,user_id=1); reconcile_buy_signal_history(c,user_id=2)
        c.execute("UPDATE quotes SET price=85,quote_time='2026-09-13T10:30:00'"); c.commit()
        reconcile_buy_signal_history(c,user_id=1)
        self.assertEqual(len(list_buy_signal_events(c,user_id=1)),1)
        self.assertEqual(len(list_buy_signal_events(c,user_id=2)),0)

if __name__=='__main__': unittest.main()
