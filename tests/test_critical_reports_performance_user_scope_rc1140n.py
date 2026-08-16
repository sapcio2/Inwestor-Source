from __future__ import annotations

from datetime import date, timedelta
import sqlite3
import unittest
from pathlib import Path

import pandas as pd

from app.database.db import init_schema
from app.database.migrations import _ensure_multi_user_data_ownership
from app.services.daily_reports import build_daily_report
from app.services.performance import (
    _cash_flow_rows,
    current_portfolio_snapshot,
    performance_metrics,
)


class CriticalReportsPerformanceUserScopeRC1140nTests(unittest.TestCase):
    def setUp(self):
        self.conn = sqlite3.connect(":memory:", check_same_thread=False)
        self.conn.row_factory = sqlite3.Row
        init_schema(self.conn)

        for uid, name, role in (
            (1, "webadmin", "ADMIN"),
            (2, "sapcio2", "USER"),
            (3, "empty", "USER"),
        ):
            self.conn.execute(
                """INSERT OR IGNORE INTO auth_users(
                    id,username,display_name,password_hash,role,enabled,
                    must_change_password,created_at,updated_at,last_login_at
                ) VALUES(?,?,?,?,?,1,0,'','','')""",
                (uid, name, name, "x", role),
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
            "xtb_id": "n-admin", "trade_time": "2026-08-01T10:00:00",
            "side": "BUY", "ticker": "AAA", "quantity": 10, "price": 8,
            "fee": 0, "account_number": "ADMIN", "account_type": "ZWYKLY",
            "amount": 80,
        })
        user_trade = self._insert_generic("trades", {
            "xtb_id": "n-user", "trade_time": "2026-08-01T10:00:00",
            "side": "BUY", "ticker": "BBB", "quantity": 5, "price": 15,
            "fee": 0, "account_number": "USER", "account_type": "ZWYKLY",
            "amount": 75,
        })

        rows = []
        for owner, op_time, op_type, amount, ticker in (
            (1, "2026-08-02T10:00:00", "Deposit", 1000.0, ""),
            (2, "2026-08-03T10:00:00", "Deposit", 200.0, ""),
            (1, "2026-08-04T10:00:00", "Dividend", 111.0, "AAA"),
            (2, "2026-08-05T10:00:00", "Dividend", 22.0, "BBB"),
        ):
            rid = self._insert_generic("cash_operations", {
                "operation_time": op_time, "operation_type": op_type,
                "amount": amount, "currency": "PLN",
                "account_number": f"U{owner}", "account_type": "ZWYKLY",
                "ticker": ticker, "instrument": f"{ticker} SA" if ticker else "",
                "comment": "",
            })
            rows.append((rid, owner))

        _ensure_multi_user_data_ownership(self.conn)
        self.conn.execute("DELETE FROM trade_owners")
        self.conn.execute("DELETE FROM cash_operation_owners")
        self.conn.execute(
            "INSERT INTO trade_owners(trade_id,user_id) VALUES(?,1)",
            (admin_trade,),
        )
        self.conn.execute(
            "INSERT INTO trade_owners(trade_id,user_id) VALUES(?,2)",
            (user_trade,),
        )
        for row_id, owner in rows:
            self.conn.execute(
                "INSERT INTO cash_operation_owners(cash_operation_id,user_id) VALUES(?,?)",
                (row_id, owner),
            )

        self._seed_private_alert_event(1, "AAA", "Admin alert", "RAPORT")
        self._seed_private_alert_event(2, "BBB", "User alert", "DYWIDENDA")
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
                if any(x in col_type for x in ("INT", "REAL", "NUM")):
                    values.append(0)
                elif name == "xtb_id":
                    discriminator = (
                        known.get("operation_time")
                        or known.get("trade_time")
                        or known.get("ticker")
                        or str(len(values))
                    )
                    values.append(
                        f"fixture-{table}-{discriminator}-"
                        f"{known.get('operation_type', known.get('side', 'row'))}"
                    )
                else:
                    values.append(f"fixture-{name}")
        sql = (
            f"INSERT INTO {table}({','.join(columns)}) "
            f"VALUES({','.join('?' for _ in columns)})"
        )
        return int(self.conn.execute(sql, values).lastrowid)

    def _seed_private_alert_event(self, user_id, ticker, title, event_type):
        today = date.today()
        alert_id = self._insert_generic("alerts", {
            "alert_key": f"n-{user_id}-{ticker}",
            "ticker": ticker,
            "company_name": f"{ticker} SA",
            "category": "RYZYKO",
            "priority": 1,
            "title": title,
            "reason": "private",
            "status": "NOWY",
            "first_seen": today.isoformat(),
            "last_seen": today.isoformat(),
        })
        event_id = self._insert_generic("calendar_events", {
            "ticker": ticker,
            "company_name": f"{ticker} SA",
            "event_type": event_type,
            "event_date": (today + timedelta(days=3)).isoformat(),
            "status": "PLANOWANE",
            "notes": f"user-{user_id}",
        })
        self.conn.execute(
            "INSERT OR REPLACE INTO alert_owners(alert_id,user_id) VALUES(?,?)",
            (alert_id, user_id),
        )
        self.conn.execute(
            "INSERT OR REPLACE INTO calendar_event_owners(calendar_event_id,user_id) VALUES(?,?)",
            (event_id, user_id),
        )

    def test_daily_report_is_private(self):
        admin = build_daily_report(self.conn, user_id=1)
        user = build_daily_report(self.conn, user_id=2)
        empty = build_daily_report(self.conn, user_id=3)

        self.assertEqual(
            [x["ticker"] for x in admin["portfolio"]["positions"]], ["AAA"]
        )
        self.assertEqual(
            [x["ticker"] for x in user["portfolio"]["positions"]], ["BBB"]
        )
        self.assertEqual(empty["portfolio"]["positions"], [])

        self.assertEqual([x["title"] for x in admin["alerts"]], ["Admin alert"])
        self.assertEqual([x["title"] for x in user["alerts"]], ["User alert"])
        self.assertEqual(empty["alerts"], [])

        self.assertEqual(
            [x["event_type"] for x in admin["upcoming_events"]], ["RAPORT"]
        )
        self.assertEqual(
            [x["event_type"] for x in user["upcoming_events"]], ["DYWIDENDA"]
        )
        self.assertEqual(empty["upcoming_events"], [])

        self.assertEqual(float(admin["dividends"][0]["gross"]), 111.0)
        self.assertEqual(float(user["dividends"][0]["gross"]), 22.0)
        self.assertEqual(empty["dividends"], [])

    def test_performance_current_and_cash_are_private(self):
        admin = current_portfolio_snapshot(self.conn, user_id=1)
        user = current_portfolio_snapshot(self.conn, user_id=2)
        empty = current_portfolio_snapshot(self.conn, user_id=3)

        self.assertEqual(admin["position_count"], 1)
        self.assertEqual(user["position_count"], 1)
        self.assertEqual(empty["position_count"], 0)

        self.assertEqual(
            [float(x["amount"]) for x in _cash_flow_rows(self.conn, user_id=1)],
            [1000.0],
        )
        self.assertEqual(
            [float(x["amount"]) for x in _cash_flow_rows(self.conn, user_id=2)],
            [200.0],
        )
        self.assertEqual(_cash_flow_rows(self.conn, user_id=3), [])

    def test_performance_user_scope_avoids_global_history(self):
        scoped = performance_metrics(self.conn, user_id=2)
        frame = pd.DataFrame(
            {
                "value": [100.0, 200.0],
                "gain": [0.0, 10.0],
                "position_count": [1, 1],
            },
            index=pd.to_datetime(["2026-08-01", "2026-08-02"]),
        )
        explicit = performance_metrics(self.conn, frame=frame, user_id=2)
        self.assertEqual(scoped["snapshot_count"], 0)
        self.assertEqual(explicit["snapshot_count"], 2)

    def test_legacy_none_scope_stays_global(self):
        report = build_daily_report(self.conn)
        self.assertEqual(
            {x["ticker"] for x in report["portfolio"]["positions"]},
            {"AAA", "BBB"},
        )
        self.assertEqual(current_portfolio_snapshot(self.conn)["position_count"], 2)

    def test_scope_is_deliberately_narrow(self):
        daily = Path("app/services/daily_reports.py").read_text(encoding="utf-8")
        perf = Path("app/services/performance.py").read_text(encoding="utf-8")
        self.assertIn("JOIN alert_owners", daily)
        self.assertIn("JOIN calendar_event_owners", daily)
        self.assertIn("JOIN cash_operation_owners", daily)
        self.assertIn("valued_positions(connection, user_id=user_id)", perf)
        self.assertNotIn("portfolio_performance_snapshot_owners", perf)


if __name__ == "__main__":
    unittest.main()
