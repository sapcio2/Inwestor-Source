from __future__ import annotations

from datetime import date, timedelta
import sqlite3
import unittest
from pathlib import Path

from app.database.db import init_schema
from app.database.migrations import _ensure_multi_user_data_ownership
from app.decision.analytics_engine import (
    _analytics_active_alerts,
    _analytics_next_event,
    _analytics_watchlist_row,
    analyze_portfolio,
    save_snapshot,
    snapshot_history,
)


class AnalyticsSnapshotsUserIsolationRC1140mTests(unittest.TestCase):
    def setUp(self):
        self.conn = sqlite3.connect(":memory:", check_same_thread=False)
        self.conn.row_factory = sqlite3.Row
        init_schema(self.conn)

        self.conn.execute(
            """INSERT OR IGNORE INTO auth_users(
                id,username,display_name,password_hash,role,enabled,
                must_change_password,created_at,updated_at,last_login_at
            ) VALUES(1,'webadmin','Admin','x','ADMIN',1,0,'','','')"""
        )
        self.conn.execute(
            """INSERT OR IGNORE INTO auth_users(
                id,username,display_name,password_hash,role,enabled,
                must_change_password,created_at,updated_at,last_login_at
            ) VALUES(2,'sapcio2','Sapcio2','x','USER',1,0,'','','')"""
        )
        self.conn.execute(
            """INSERT OR IGNORE INTO auth_users(
                id,username,display_name,password_hash,role,enabled,
                must_change_password,created_at,updated_at,last_login_at
            ) VALUES(3,'empty','Empty','x','USER',1,0,'','','')"""
        )

        for ticker, price in (("AAA", 10.0), ("BBB", 20.0)):
            self.conn.execute(
                "INSERT OR REPLACE INTO instruments("
                "ticker,ticker_full,name,market,currency"
                ") VALUES(?,?,?,?,?)",
                (ticker, f"{ticker}.PL", f"{ticker} SA", "GPW", "PLN"),
            )
            self.conn.execute(
                "INSERT OR REPLACE INTO quotes(ticker,price,quote_time) VALUES(?,?,?)",
                (ticker, price, "2026-08-16T10:00:00"),
            )

        admin_trade = self._insert_generic("trades", {
            "xtb_id":"analytics-admin","trade_time":"2026-08-01T10:00:00",
            "side":"BUY","ticker":"AAA","quantity":10,"price":8,"fee":0,
            "account_number":"ADMIN","account_type":"ZWYKLY","amount":80,
        })
        user_trade = self._insert_generic("trades", {
            "xtb_id":"analytics-user","trade_time":"2026-08-01T10:00:00",
            "side":"BUY","ticker":"BBB","quantity":5,"price":15,"fee":0,
            "account_number":"USER","account_type":"ZWYKLY","amount":75,
        })

        self.conn.execute(
            "INSERT OR IGNORE INTO watchlist("
            "market,ticker,name,currency,buy1,buy2,buy3,enabled"
            ") VALUES('GPW','AAA','AAA SA','PLN',9,8,7,1)"
        )
        self.conn.execute(
            "INSERT OR IGNORE INTO watchlist("
            "market,ticker,name,currency,buy1,buy2,buy3,enabled"
            ") VALUES('GPW','BBB','BBB SA','PLN',19,18,17,1)"
        )

        _ensure_multi_user_data_ownership(self.conn)

        self.conn.execute("DELETE FROM trade_owners WHERE trade_id=?", (admin_trade,))
        self.conn.execute("DELETE FROM trade_owners WHERE trade_id=?", (user_trade,))
        self.conn.execute(
            "INSERT INTO trade_owners(trade_id,user_id) VALUES(?,1)",
            (admin_trade,),
        )
        self.conn.execute(
            "INSERT INTO trade_owners(trade_id,user_id) VALUES(?,2)",
            (user_trade,),
        )

        self._seed_private_watchlist()
        self._seed_private_alerts_and_events()

        self.conn.execute("DELETE FROM analytics_snapshot_owners")
        self.conn.execute("DELETE FROM analytics_snapshots")
        self.conn.commit()

    def tearDown(self):
        self.conn.close()

    def _insert_generic(self, table, known):
        columns, values = [], []
        for row in self.conn.execute(f"PRAGMA table_info({table})").fetchall():
            name = str(row["name"])
            col_type = str(row["type"] or "").upper()
            if bool(row["pk"]):
                continue
            if name in known:
                columns.append(name)
                values.append(known[name])
            elif bool(row["notnull"]) and row["dflt_value"] is None:
                columns.append(name)
                values.append(
                    0 if any(t in col_type for t in ("INT","REAL","NUM"))
                    else f"fixture-{name}"
                )
        sql = (
            f"INSERT INTO {table}({','.join(columns)}) "
            f"VALUES({','.join('?' for _ in columns)})"
        )
        return int(self.conn.execute(sql, values).lastrowid)

    def _seed_private_watchlist(self):
        rows = self.conn.execute(
            "SELECT id,ticker FROM watchlist WHERE ticker IN ('AAA','BBB')"
        ).fetchall()
        by_ticker = {row["ticker"]: int(row["id"]) for row in rows}
        schema = {
            row["name"]
            for row in self.conn.execute(
                "PRAGMA table_info(user_watchlist_settings)"
            ).fetchall()
        }
        for uid, ticker, buy1 in ((1,"AAA",9.0),(2,"BBB",19.0)):
            values = {"user_id":uid, "watchlist_id":by_ticker[ticker]}
            defaults = {
                "enabled":1,"group_name":"","buy1":buy1,"buy2":None,"buy3":None,
                "fair_value":None,"fair_value_source":"","stop_loss":None,
                "take_profit":None,"target_weight":None,"notes":"",
            }
            values.update({k:v for k,v in defaults.items() if k in schema})
            names = list(values)
            self.conn.execute(
                f"INSERT OR REPLACE INTO user_watchlist_settings({','.join(names)}) "
                f"VALUES({','.join('?' for _ in names)})",
                [values[n] for n in names],
            )

    def _seed_private_alerts_and_events(self):
        today = date.today()
        event_date = (today + timedelta(days=3)).isoformat()

        admin_alert = self._insert_generic("alerts", {
            "alert_key":"analytics-admin-alert","ticker":"AAA",
            "company_name":"AAA SA","category":"RYZYKO","priority":1,
            "title":"Admin analytics alert","reason":"admin only","status":"NOWY",
            "first_seen":today.isoformat(),"last_seen":today.isoformat(),
        })
        user_alert = self._insert_generic("alerts", {
            "alert_key":"analytics-user-alert","ticker":"AAA",
            "company_name":"AAA SA","category":"RYZYKO","priority":1,
            "title":"User analytics alert","reason":"user only","status":"NOWY",
            "first_seen":today.isoformat(),"last_seen":today.isoformat(),
        })

        admin_event = self._insert_generic("calendar_events", {
            "ticker":"AAA","company_name":"AAA SA","event_type":"RAPORT",
            "event_date":event_date,"status":"PLANOWANE","notes":"admin analytics event",
        })
        user_event = self._insert_generic("calendar_events", {
            "ticker":"AAA","company_name":"AAA SA","event_type":"DYWIDENDA",
            "event_date":event_date,"status":"PLANOWANE","notes":"user analytics event",
        })

        self.conn.execute(
            "INSERT OR REPLACE INTO alert_owners(alert_id,user_id) VALUES(?,1)",
            (admin_alert,),
        )
        self.conn.execute(
            "INSERT OR REPLACE INTO alert_owners(alert_id,user_id) VALUES(?,2)",
            (user_alert,),
        )
        self.conn.execute(
            "INSERT OR REPLACE INTO calendar_event_owners(calendar_event_id,user_id) VALUES(?,1)",
            (admin_event,),
        )
        self.conn.execute(
            "INSERT OR REPLACE INTO calendar_event_owners(calendar_event_id,user_id) VALUES(?,2)",
            (user_event,),
        )

    def test_analyze_portfolio_is_private_per_user(self):
        admin = analyze_portfolio(self.conn, user_id=1)
        user = analyze_portfolio(self.conn, user_id=2)
        empty = analyze_portfolio(self.conn, user_id=3)

        self.assertEqual([row["ticker"] for row in admin["positions"]], ["AAA"])
        self.assertEqual([row["ticker"] for row in user["positions"]], ["BBB"])
        self.assertEqual(empty["positions"], [])
        self.assertEqual(int(empty["position_count"]), 0)

    def test_private_watchlist_membership_and_levels(self):
        admin = _analytics_watchlist_row(
            self.conn, market="GPW", ticker="AAA", user_id=1
        )
        foreign = _analytics_watchlist_row(
            self.conn, market="GPW", ticker="AAA", user_id=2
        )
        user = _analytics_watchlist_row(
            self.conn, market="GPW", ticker="BBB", user_id=2
        )
        self.assertIsNotNone(admin)
        self.assertIsNone(foreign)
        self.assertEqual(float(admin["buy1"]), 9.0)
        self.assertEqual(float(user["buy1"]), 19.0)

    def test_alerts_and_calendar_are_private(self):
        self.assertEqual(
            [r["title"] for r in _analytics_active_alerts(
                self.conn, ticker="AAA", user_id=1
            )],
            ["Admin analytics alert"],
        )
        self.assertEqual(
            [r["title"] for r in _analytics_active_alerts(
                self.conn, ticker="AAA", user_id=2
            )],
            ["User analytics alert"],
        )
        self.assertEqual(
            _analytics_next_event(
                self.conn, ticker="AAA", user_id=1
            )["event_type"],
            "RAPORT",
        )
        self.assertEqual(
            _analytics_next_event(
                self.conn, ticker="AAA", user_id=2
            )["event_type"],
            "DYWIDENDA",
        )

    def test_snapshot_history_is_private(self):
        admin_analysis = analyze_portfolio(self.conn, user_id=1)
        user_analysis = analyze_portfolio(self.conn, user_id=2)

        admin_id = save_snapshot(self.conn, admin_analysis, user_id=1)
        user_id = save_snapshot(self.conn, user_analysis, user_id=2)

        self.assertEqual(
            [int(r["id"]) for r in snapshot_history(self.conn, user_id=1)],
            [admin_id],
        )
        self.assertEqual(
            [int(r["id"]) for r in snapshot_history(self.conn, user_id=2)],
            [user_id],
        )
        self.assertEqual(snapshot_history(self.conn, user_id=3), [])

    def test_legacy_unowned_snapshot_bootstraps_to_admin(self):
        cursor = self.conn.execute(
            """
            INSERT INTO analytics_snapshots(
                created_at,portfolio_value_pln,portfolio_gain_pln,
                portfolio_score,confidence,position_count,analysis_json
            ) VALUES('2026-08-15T10:00:00',1000,50,70,80,1,'{}')
            """
        )
        snapshot_id = int(cursor.lastrowid)
        self.conn.commit()

        _ensure_multi_user_data_ownership(self.conn)
        owner = self.conn.execute(
            "SELECT user_id FROM analytics_snapshot_owners "
            "WHERE analytics_snapshot_id=?",
            (snapshot_id,),
        ).fetchone()
        self.assertIsNotNone(owner)
        self.assertEqual(int(owner["user_id"]), 1)

    def test_legacy_none_scope_remains_global(self):
        global_analysis = analyze_portfolio(self.conn)
        self.assertEqual(
            {row["ticker"] for row in global_analysis["positions"]},
            {"AAA", "BBB"},
        )

        snapshot_id = save_snapshot(self.conn, global_analysis)
        rows = snapshot_history(self.conn)
        self.assertEqual([int(r["id"]) for r in rows], [snapshot_id])

    def test_contract_wiring(self):
        text = Path("app/decision/analytics_engine.py").read_text(encoding="utf-8")
        self.assertIn("valued_positions(connection, user_id=user_id)", text)
        self.assertIn("user_id=user_id,", text)
        self.assertIn("_analytics_watchlist_row(", text)
        self.assertIn("_analytics_active_alerts(", text)
        self.assertIn("_analytics_next_event(", text)
        self.assertIn("analytics_snapshot_owners", text)


if __name__ == "__main__":
    unittest.main()
