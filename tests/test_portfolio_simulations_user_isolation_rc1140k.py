import sqlite3
import unittest
from pathlib import Path

from app.database.db import init_schema
from app.database.migrations import _ensure_multi_user_data_ownership
from app.services.portfolio_simulator import save_scenario, simulation_by_id, simulation_history


class PortfolioSimulationsUserIsolationRC1140kTests(unittest.TestCase):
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
        self.conn.execute("DELETE FROM portfolio_simulation_owners")
        self.conn.execute("DELETE FROM portfolio_simulations")
        self.conn.commit()

    def tearDown(self):
        self.conn.close()

    def result(self, value, marker):
        return {
            "created_at": f"2026-08-16T11:{marker}:00",
            "starting_cash_pln": float(value),
            "cash_after_pln": float(value) / 2.0,
            "projected_total_pln": float(value) * 2.0,
            "realized_pln": 0.0,
            "top3_pct": 30.0,
            "top5_pct": 50.0,
            "max_position_pct": 20.0,
            "actions": [],
            "positions": [],
            "warnings": [],
            "stress": [],
        }

    def test_new_scenario_is_owned_only_by_current_user(self):
        sid = save_scenario(self.conn, "user-plan", self.result(1000, "01"), user_id=2)
        rows = self.conn.execute(
            "SELECT user_id FROM portfolio_simulation_owners WHERE portfolio_simulation_id=?",
            (sid,),
        ).fetchall()
        self.assertEqual([int(r["user_id"]) for r in rows], [2])
        _ensure_multi_user_data_ownership(self.conn)
        rows = self.conn.execute(
            "SELECT user_id FROM portfolio_simulation_owners WHERE portfolio_simulation_id=?",
            (sid,),
        ).fetchall()
        self.assertEqual([int(r["user_id"]) for r in rows], [2])

    def test_admin_and_user_histories_are_independent(self):
        save_scenario(self.conn, "admin-plan", self.result(5000, "02"), user_id=1)
        save_scenario(self.conn, "user-plan", self.result(900, "03"), user_id=2)
        self.assertEqual([r["name"] for r in simulation_history(self.conn, user_id=1)], ["admin-plan"])
        self.assertEqual([r["name"] for r in simulation_history(self.conn, user_id=2)], ["user-plan"])

    def test_user_cannot_load_admin_scenario_by_id(self):
        sid = save_scenario(self.conn, "admin-plan", self.result(7000, "04"), user_id=1)
        self.assertIsNone(simulation_by_id(self.conn, sid, user_id=2))
        row = simulation_by_id(self.conn, sid, user_id=1)
        self.assertIsNotNone(row)
        self.assertEqual(row["name"], "admin-plan")

    def test_true_legacy_unowned_scenario_is_assigned_to_admin(self):
        cur = self.conn.execute(
            "INSERT INTO portfolio_simulations(created_at,name,starting_cash_pln,cash_after_pln,"
            "projected_total_pln,realized_pln,top3_pct,top5_pct,scenario_json) "
            "VALUES('2026-08-15T10:00:00','legacy',1000,500,2000,0,30,50,'{}')"
        )
        sid = int(cur.lastrowid)
        self.conn.commit()
        _ensure_multi_user_data_ownership(self.conn)
        row = self.conn.execute(
            "SELECT user_id FROM portfolio_simulation_owners WHERE portfolio_simulation_id=?",
            (sid,),
        ).fetchone()
        self.assertIsNotNone(row)
        self.assertEqual(int(row["user_id"]), 1)

    def test_legacy_contract_and_desktop_canonical_read(self):
        sid = save_scenario(self.conn, "legacy-call", self.result(333, "05"))
        history = simulation_history(self.conn)
        self.assertEqual(len(history), 1)
        self.assertEqual(history[0]["name"], "legacy-call")
        row = simulation_by_id(self.conn, sid)
        self.assertEqual(row["name"], "legacy-call")

        ui = Path("app/ui/portfolio_simulator_tab.py").read_text(encoding="utf-8")
        self.assertIn("simulation_by_id,", ui)
        start = ui.index("def load_history")
        section = ui[start:start + 800]
        self.assertIn("row = simulation_by_id(", section)
        self.assertNotIn("FROM portfolio_simulations", section)


if __name__ == "__main__":
    unittest.main()
