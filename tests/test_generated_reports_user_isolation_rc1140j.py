import sqlite3
import unittest

from app.database.db import init_schema
from app.database.migrations import _ensure_multi_user_data_ownership
from app.services.daily_reports import generated_report_history, save_report_snapshot


class GeneratedReportsUserIsolationRC1140jTests(unittest.TestCase):
    def setUp(self):
        self.conn = sqlite3.connect(":memory:", check_same_thread=False)
        self.conn.row_factory = sqlite3.Row
        init_schema(self.conn)
        self.conn.execute("INSERT OR IGNORE INTO auth_users(id,username,display_name,password_hash,role,enabled,must_change_password,created_at,updated_at,last_login_at) VALUES(1,'webadmin','Admin','x','ADMIN',1,0,'','','')")
        self.conn.execute("INSERT OR IGNORE INTO auth_users(id,username,display_name,password_hash,role,enabled,must_change_password,created_at,updated_at,last_login_at) VALUES(2,'sapcio2','Sapcio2','x','USER',1,0,'','','')")
        _ensure_multi_user_data_ownership(self.conn)
        self.conn.execute("DELETE FROM generated_report_owners")
        self.conn.execute("DELETE FROM generated_reports")
        self.conn.commit()

    def tearDown(self):
        self.conn.close()

    def report(self, value, marker):
        return {
            "generated_at": f"2026-08-16T10:{marker}:00",
            "report_date": "2026-08-16",
            "portfolio": {"total_value": float(value), "total_gain": float(value)/10},
            "risk": {"score": 80},
            "alerts": [],
            "upcoming_events": [],
        }

    def test_new_report_is_owned_only_by_current_user(self):
        rid = save_report_snapshot(self.conn, self.report(1200, "01"), user_id=2)
        rows = self.conn.execute("SELECT user_id FROM generated_report_owners WHERE generated_report_id=?", (rid,)).fetchall()
        self.assertEqual([int(r["user_id"]) for r in rows], [2])
        _ensure_multi_user_data_ownership(self.conn)
        rows = self.conn.execute("SELECT user_id FROM generated_report_owners WHERE generated_report_id=?", (rid,)).fetchall()
        self.assertEqual([int(r["user_id"]) for r in rows], [2])

    def test_admin_and_user_histories_are_independent(self):
        save_report_snapshot(self.conn, self.report(5000, "02"), user_id=1)
        save_report_snapshot(self.conn, self.report(900, "03"), user_id=2)
        self.assertEqual([float(r["total_value_pln"]) for r in generated_report_history(self.conn, user_id=1)], [5000.0])
        self.assertEqual([float(r["total_value_pln"]) for r in generated_report_history(self.conn, user_id=2)], [900.0])

    def test_user_without_report_does_not_inherit_admin(self):
        save_report_snapshot(self.conn, self.report(7000, "04"), user_id=1)
        self.assertEqual(generated_report_history(self.conn, user_id=2), [])

    def test_true_legacy_unowned_report_is_assigned_to_admin(self):
        cur = self.conn.execute("INSERT INTO generated_reports(created_at,report_date,total_value_pln,total_gain_pln,risk_score,active_alerts,upcoming_events,html_path,text_path) VALUES('2026-08-15T10:00:00','2026-08-15',2000,200,70,0,0,'','')")
        rid = int(cur.lastrowid)
        self.conn.commit()
        _ensure_multi_user_data_ownership(self.conn)
        row = self.conn.execute("SELECT user_id FROM generated_report_owners WHERE generated_report_id=?", (rid,)).fetchone()
        self.assertIsNotNone(row)
        self.assertEqual(int(row["user_id"]), 1)

    def test_legacy_save_and_history_contract_still_work(self):
        rid = save_report_snapshot(self.conn, self.report(333, "05"))
        self.assertGreater(rid, 0)
        rows = generated_report_history(self.conn)
        self.assertEqual(len(rows), 1)
        self.assertEqual(float(rows[0]["total_value_pln"]), 333.0)


if __name__ == "__main__":
    unittest.main()
