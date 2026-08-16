from __future__ import annotations

from datetime import date, timedelta
import sqlite3
import unittest
from pathlib import Path

from app.database.db import init_schema
from app.database.migrations import _ensure_multi_user_data_ownership
from app.services.decision_assistant import (
    _active_alerts,
    _position_summary,
    _upcoming_events,
    _watchlist_row,
    analysis_by_id,
    analysis_history,
    save_analysis,
)


class DecisionAssistantUserIsolationRC1140lTests(unittest.TestCase):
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
            "INSERT OR REPLACE INTO instruments(ticker,ticker_full,name,market,currency) "
            "VALUES('AAA','AAA.PL','AAA SA','GPW','PLN')"
        )
        self.conn.execute(
            "INSERT OR REPLACE INTO instruments(ticker,ticker_full,name,market,currency) "
            "VALUES('BBB','BBB.PL','BBB SA','GPW','PLN')"
        )
        self.conn.execute(
            "INSERT OR REPLACE INTO quotes(ticker,price,quote_time) "
            "VALUES('AAA',10,'2026-08-16T10:00:00')"
        )
        self.conn.execute(
            "INSERT OR REPLACE INTO quotes(ticker,price,quote_time) "
            "VALUES('BBB',20,'2026-08-16T10:00:00')"
        )

        admin_trade = self._insert_generic("trades", {
            "xtb_id":"da-admin","trade_time":"2026-08-01T10:00:00","side":"BUY",
            "ticker":"AAA","quantity":10,"price":8,"fee":0,
            "account_number":"ADMIN","account_type":"ZWYKLY","amount":80,
        })
        user_trade = self._insert_generic("trades", {
            "xtb_id":"da-user","trade_time":"2026-08-01T10:00:00","side":"BUY",
            "ticker":"BBB","quantity":5,"price":15,"fee":0,
            "account_number":"USER","account_type":"ZWYKLY","amount":75,
        })

        self.conn.execute(
            "INSERT OR IGNORE INTO watchlist(market,ticker,name,currency,buy1,buy2,buy3,enabled) "
            "VALUES('GPW','AAA','AAA SA','PLN',9,8,7,1)"
        )
        self.conn.execute(
            "INSERT OR IGNORE INTO watchlist(market,ticker,name,currency,buy1,buy2,buy3,enabled) "
            "VALUES('GPW','BBB','BBB SA','PLN',19,18,17,1)"
        )

        _ensure_multi_user_data_ownership(self.conn)

        self.conn.execute("DELETE FROM trade_owners WHERE trade_id=?", (admin_trade,))
        self.conn.execute("DELETE FROM trade_owners WHERE trade_id=?", (user_trade,))
        self.conn.execute("INSERT INTO trade_owners(trade_id,user_id) VALUES(?,1)", (admin_trade,))
        self.conn.execute("INSERT INTO trade_owners(trade_id,user_id) VALUES(?,2)", (user_trade,))

        self._seed_private_watchlist()
        self._seed_private_alerts_and_events()

        self.conn.execute("DELETE FROM decision_analysis_owners")
        self.conn.execute("DELETE FROM decision_analyses")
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
        sql = f"INSERT INTO {table}({','.join(columns)}) VALUES({','.join('?' for _ in columns)})"
        return int(self.conn.execute(sql, values).lastrowid)

    def _seed_private_watchlist(self):
        rows = self.conn.execute(
            "SELECT id,ticker FROM watchlist WHERE ticker IN ('AAA','BBB')"
        ).fetchall()
        by_ticker = {row["ticker"]: int(row["id"]) for row in rows}
        schema = {
            row["name"] for row in
            self.conn.execute("PRAGMA table_info(user_watchlist_settings)").fetchall()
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
            "alert_key":"da-admin-alert","ticker":"AAA","company_name":"AAA SA",
            "category":"RYZYKO","priority":1,"title":"Admin alert",
            "reason":"admin only","status":"NOWY",
            "first_seen":today.isoformat(),"last_seen":today.isoformat(),
        })
        user_alert = self._insert_generic("alerts", {
            "alert_key":"da-user-alert","ticker":"AAA","company_name":"AAA SA",
            "category":"RYZYKO","priority":1,"title":"User alert",
            "reason":"user only","status":"NOWY",
            "first_seen":today.isoformat(),"last_seen":today.isoformat(),
        })

        admin_event = self._insert_generic("calendar_events", {
            "ticker":"AAA","company_name":"AAA SA","event_type":"RAPORT",
            "event_date":event_date,"status":"PLANOWANE","notes":"admin event",
        })
        user_event = self._insert_generic("calendar_events", {
            "ticker":"AAA","company_name":"AAA SA","event_type":"DYWIDENDA",
            "event_date":event_date,"status":"PLANOWANE","notes":"user event",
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

    @staticmethod
    def _analysis(ticker, marker):
        return {
            "created_at":f"2026-08-16T12:{marker}:00",
            "ticker":ticker,"name":f"{ticker} SA","planned_shares":10,
            "available_cash":10000.0,"purchase_amount_pln":100.0,
            "current_weight_pct":5.0,"projected_weight_pct":6.0,
            "technical_score":70.0,"fundamental_score":80.0,
            "combined_score":76.0,"watch_signal":"KUP 1",
            "decision":"KUP MAŁĄ TRANSZĘ","confidence":70,
        }

    def test_analysis_history_and_detail_are_private(self):
        admin_id = save_analysis(self.conn, self._analysis("AAA","01"), user_id=1)
        user_id = save_analysis(self.conn, self._analysis("BBB","02"), user_id=2)
        self.assertEqual([r["id"] for r in analysis_history(self.conn,user_id=1)], [admin_id])
        self.assertEqual([r["id"] for r in analysis_history(self.conn,user_id=2)], [user_id])
        self.assertIsNone(analysis_by_id(self.conn, admin_id, user_id=2))
        self.assertEqual(int(analysis_by_id(self.conn,user_id,user_id=2)["id"]), user_id)

    def test_legacy_unowned_analysis_bootstraps_to_admin(self):
        cur = self.conn.execute(
            "INSERT INTO decision_analyses(created_at,ticker,company_name,planned_shares,"
            "available_cash,purchase_amount_pln,current_weight_pct,projected_weight_pct,"
            "technical_score,fundamental_score,combined_score,watch_signal,decision,"
            "confidence,analysis_json) VALUES("
            "'2026-08-15T10:00:00','AAA','AAA SA',0,0,0,0,0,0,0,0,'','CZEKAJ',50,'{}')"
        )
        aid = int(cur.lastrowid)
        self.conn.commit()
        _ensure_multi_user_data_ownership(self.conn)
        owner = self.conn.execute(
            "SELECT user_id FROM decision_analysis_owners WHERE decision_analysis_id=?",
            (aid,),
        ).fetchone()
        self.assertEqual(int(owner["user_id"]), 1)

    def test_position_summary_is_private(self):
        self.assertEqual(float(_position_summary(self.conn,"AAA",user_id=1)["shares"]), 10.0)
        self.assertEqual(float(_position_summary(self.conn,"AAA",user_id=2)["shares"]), 0.0)
        self.assertEqual(float(_position_summary(self.conn,"BBB",user_id=2)["shares"]), 5.0)

    def test_alerts_and_calendar_are_private(self):
        self.assertEqual(
            [r["title"] for r in _active_alerts(self.conn,"AAA",user_id=1)],
            ["Admin alert"],
        )
        self.assertEqual(
            [r["title"] for r in _active_alerts(self.conn,"AAA",user_id=2)],
            ["User alert"],
        )
        self.assertEqual(
            [r["notes"] for r in _upcoming_events(self.conn,"AAA",user_id=1)],
            ["admin event"],
        )
        self.assertEqual(
            [r["notes"] for r in _upcoming_events(self.conn,"AAA",user_id=2)],
            ["user event"],
        )

    def test_watchlist_private_membership_and_levels(self):
        admin = _watchlist_row(self.conn,market="GPW",ticker="AAA",user_id=1)
        foreign = _watchlist_row(self.conn,market="GPW",ticker="AAA",user_id=2)
        user = _watchlist_row(self.conn,market="GPW",ticker="BBB",user_id=2)
        self.assertIsNotNone(admin)
        self.assertIsNone(foreign)
        self.assertEqual(float(admin["buy1"]), 9.0)
        self.assertEqual(float(user["buy1"]), 19.0)

    def test_legacy_contract_and_desktop_canonical_detail(self):
        aid = save_analysis(self.conn, self._analysis("AAA","03"))
        self.assertEqual(len(analysis_history(self.conn)), 1)
        self.assertEqual(int(analysis_by_id(self.conn,aid)["id"]), aid)

        ui = Path("app/ui/decision_assistant_tab.py").read_text(encoding="utf-8")
        self.assertIn("analysis_by_id,", ui)
        section = ui[ui.index("def show_history_item"):][:900]
        self.assertIn("row = analysis_by_id(", section)
        self.assertNotIn("FROM decision_analyses", section)

    def test_analyze_decision_user_id_wiring_contract(self):
        text = Path("app/services/decision_assistant.py").read_text(encoding="utf-8")
        self.assertIn("_position_summary(connection, ticker, user_id=user_id)", text)
        self.assertIn("_active_alerts(connection, ticker, user_id=user_id)", text)
        self.assertIn("watch = _watchlist_row(", text)
        self.assertIn("user_id=user_id", text)


if __name__ == "__main__":
    unittest.main()
