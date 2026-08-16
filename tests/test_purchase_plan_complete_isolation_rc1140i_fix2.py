from __future__ import annotations

import sqlite3
import unittest

from app.database.db import init_schema
from app.database.migrations import _ensure_multi_user_data_ownership
from app.decision.action_planner import save_cash_plan
from app.services.daily_reports import _latest_purchase_plan


class PurchasePlanCompleteIsolationRC1140iFix2Tests(unittest.TestCase):
    def setUp(self):
        self.conn = sqlite3.connect(":memory:", check_same_thread=False)
        self.conn.row_factory = sqlite3.Row
        init_schema(self.conn)

        self.conn.execute(
            "INSERT OR IGNORE INTO auth_users("
            "id,username,display_name,password_hash,role,enabled,"
            "must_change_password,created_at,updated_at,last_login_at"
            ") VALUES(1,'webadmin','Admin','x','ADMIN',1,0,'','','')"
        )
        self.conn.execute(
            "INSERT OR IGNORE INTO auth_users("
            "id,username,display_name,password_hash,role,enabled,"
            "must_change_password,created_at,updated_at,last_login_at"
            ") VALUES(2,'sapcio2','Sapcio2','x','USER',1,0,'','','')"
        )
        _ensure_multi_user_data_ownership(self.conn)
        self.conn.execute("DELETE FROM purchase_plan_owners")
        self.conn.execute("DELETE FROM purchase_plans")
        self.conn.commit()

    def tearDown(self):
        self.conn.close()

    @staticmethod
    def _plan(cash, marker):
        return {
            "created_at": f"2026-08-16T10:{marker}:00",
            "available_cash": float(cash),
            "reserve_pct": 10.0,
            "reserve": float(cash) * 0.1,
            "deployable": float(cash) * 0.9,
            "allocated": 0.0,
            "remaining": float(cash) * 0.9,
            "max_position_pct": 15.0,
            "rows": [],
        }

    def test_save_cash_plan_assigns_only_current_user(self):
        plan_id = save_cash_plan(
            self.conn,
            self._plan(900.0, "01"),
            user_id=2,
        )
        owners = self.conn.execute(
            "SELECT user_id FROM purchase_plan_owners "
            "WHERE purchase_plan_id=? ORDER BY user_id",
            (plan_id,),
        ).fetchall()
        self.assertEqual([int(r["user_id"]) for r in owners], [2])

        _ensure_multi_user_data_ownership(self.conn)
        owners = self.conn.execute(
            "SELECT user_id FROM purchase_plan_owners "
            "WHERE purchase_plan_id=? ORDER BY user_id",
            (plan_id,),
        ).fetchall()
        self.assertEqual([int(r["user_id"]) for r in owners], [2])

    def test_latest_plan_is_private_per_user(self):
        save_cash_plan(
            self.conn,
            self._plan(5000.0, "02"),
            user_id=1,
        )
        save_cash_plan(
            self.conn,
            self._plan(900.0, "03"),
            user_id=2,
        )

        admin = _latest_purchase_plan(self.conn, user_id=1)
        user = _latest_purchase_plan(self.conn, user_id=2)

        self.assertIsNotNone(admin)
        self.assertIsNotNone(user)
        self.assertEqual(float(admin["available_cash"]), 5000.0)
        self.assertEqual(float(user["available_cash"]), 900.0)

    def test_user_without_plan_does_not_inherit_admin_latest(self):
        save_cash_plan(
            self.conn,
            self._plan(7000.0, "04"),
            user_id=1,
        )
        user = _latest_purchase_plan(self.conn, user_id=2)
        self.assertIsNone(user)

    def test_legacy_latest_plan_remains_global_for_desktop_compat(self):
        save_cash_plan(
            self.conn,
            self._plan(1000.0, "05"),
            user_id=1,
        )
        save_cash_plan(
            self.conn,
            self._plan(2000.0, "06"),
            user_id=2,
        )
        latest = _latest_purchase_plan(self.conn)
        self.assertIsNotNone(latest)
        self.assertEqual(float(latest["available_cash"]), 2000.0)

    def test_legacy_save_cash_plan_signature_still_works(self):
        plan_id = save_cash_plan(
            self.conn,
            self._plan(333.0, "07"),
        )
        row = self.conn.execute(
            "SELECT available_cash FROM purchase_plans WHERE id=?",
            (plan_id,),
        ).fetchone()
        self.assertEqual(float(row["available_cash"]), 333.0)


if __name__ == "__main__":
    unittest.main()
