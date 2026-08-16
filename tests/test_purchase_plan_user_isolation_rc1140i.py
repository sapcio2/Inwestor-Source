from __future__ import annotations

from datetime import datetime
import sqlite3
import unittest

from app.database.db import init_schema
from app.database.migrations import _ensure_multi_user_data_ownership
from app.services.planner import save_plan


class PurchasePlanUserIsolationRC1140iTests(unittest.TestCase):
    def setUp(self):
        self.conn = sqlite3.connect(":memory:", check_same_thread=False)
        self.conn.row_factory = sqlite3.Row
        init_schema(self.conn)

        self.conn.execute(
            "INSERT OR IGNORE INTO auth_users(id,username,display_name,password_hash,role,enabled,must_change_password,created_at,updated_at,last_login_at) "
            "VALUES(1,'webadmin','Admin','x','ADMIN',1,0,'','','')"
        )
        self.conn.execute(
            "INSERT OR IGNORE INTO auth_users(id,username,display_name,password_hash,role,enabled,must_change_password,created_at,updated_at,last_login_at) "
            "VALUES(2,'sapcio2','Sapcio2','x','USER',1,0,'','','')"
        )

        _ensure_multi_user_data_ownership(self.conn)
        self.conn.execute("DELETE FROM purchase_plan_owners")
        self.conn.execute("DELETE FROM purchase_plans")
        self.conn.commit()

    def tearDown(self):
        self.conn.close()

    @staticmethod
    def _plan(cash, reserve_pct=10.0):
        return {
            "created_at": datetime.now().isoformat(timespec="seconds"),
            "cash": float(cash),
            "reserve_pct": float(reserve_pct),
            "investable": float(cash) * (1.0 - reserve_pct / 100.0),
            "allocated": 0.0,
            "cash_left": float(cash),
            "purchases": [],
        }

    def test_new_user_plan_is_owned_only_by_user(self):
        save_plan(self.conn, self._plan(1200.0), 15.0, user_id=2)

        row = self.conn.execute(
            "SELECT p.id,p.available_cash,o.user_id "
            "FROM purchase_plans p "
            "JOIN purchase_plan_owners o ON o.purchase_plan_id=p.id"
        ).fetchone()

        self.assertIsNotNone(row)
        self.assertEqual(float(row["available_cash"]), 1200.0)
        self.assertEqual(int(row["user_id"]), 2)

        _ensure_multi_user_data_ownership(self.conn)

        owner = self.conn.execute(
            "SELECT user_id FROM purchase_plan_owners WHERE purchase_plan_id=?",
            (int(row["id"]),),
        ).fetchone()
        self.assertEqual(int(owner["user_id"]), 2)

    def test_admin_and_user_purchase_plans_are_independent(self):
        save_plan(self.conn, self._plan(5000.0), 20.0, user_id=1)
        save_plan(self.conn, self._plan(900.0), 10.0, user_id=2)

        admin = self.conn.execute(
            "SELECT p.available_cash FROM purchase_plans p "
            "JOIN purchase_plan_owners o ON o.purchase_plan_id=p.id "
            "WHERE o.user_id=1 ORDER BY p.id"
        ).fetchall()
        user = self.conn.execute(
            "SELECT p.available_cash FROM purchase_plans p "
            "JOIN purchase_plan_owners o ON o.purchase_plan_id=p.id "
            "WHERE o.user_id=2 ORDER BY p.id"
        ).fetchall()

        self.assertEqual([float(r["available_cash"]) for r in admin], [5000.0])
        self.assertEqual([float(r["available_cash"]) for r in user], [900.0])

    def test_true_legacy_unowned_plan_is_assigned_to_admin(self):
        cursor = self.conn.execute(
            "INSERT INTO purchase_plans(created_at,available_cash,reserve_pct,max_position_pct,plan_json) "
            "VALUES('2026-08-15T10:00:00',2000,10,15,'{}')"
        )
        legacy_id = int(cursor.lastrowid)
        self.conn.commit()

        _ensure_multi_user_data_ownership(self.conn)

        owner = self.conn.execute(
            "SELECT user_id FROM purchase_plan_owners WHERE purchase_plan_id=?",
            (legacy_id,),
        ).fetchone()
        self.assertIsNotNone(owner)
        self.assertEqual(int(owner["user_id"]), 1)

    def test_legacy_save_plan_signature_still_works(self):
        save_plan(self.conn, self._plan(333.0), 12.0)
        row = self.conn.execute(
            "SELECT available_cash FROM purchase_plans ORDER BY id DESC LIMIT 1"
        ).fetchone()
        self.assertIsNotNone(row)
        self.assertEqual(float(row["available_cash"]), 333.0)


if __name__ == "__main__":
    unittest.main()
