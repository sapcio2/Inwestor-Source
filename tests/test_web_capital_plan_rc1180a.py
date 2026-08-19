from __future__ import annotations

import sqlite3
import unittest

from app.decision.capital_management import save_user_cash_reserve_pct
from app.services.web_capital_plan import build_web_capital_plan


class WebCapitalPlanRC1180aTests(unittest.TestCase):
    def setUp(self):
        self.conn = sqlite3.connect(":memory:")
        self.conn.row_factory = sqlite3.Row
        self.conn.executescript("""
        CREATE TABLE capital_settings(key TEXT PRIMARY KEY,value REAL NOT NULL);
        CREATE TABLE auth_users(id INTEGER PRIMARY KEY,username TEXT NOT NULL,role TEXT NOT NULL);
        INSERT INTO auth_users(id,username,role) VALUES(1,'admin','ADMIN'),(2,'user','USER');
        INSERT INTO capital_settings(key,value) VALUES
          ('portfolio_risk_pct',1),('max_position_pct',12),('min_cash_reserve_pct',5),
          ('safe_kelly_multiplier',0.25),('default_stop_pct',12),
          ('max_single_tranche_pct',35),('ike_max_share_pct',45);
        """)
        self.conn.commit()

    def portfolio(self, cash=10000.0):
        return {
            "summary": {"value_pln": 100000.0, "available_cash_pln": cash},
            "cash": {"available": cash},
            "positions": [
                {"market":"GPW","ticker":"AAA","name":"AAA","account_number":"1","account_type":"ZWYKŁY","value_pln":15000.0,"position_weight_pct":15.0},
                {"market":"GPW","ticker":"BBB","name":"BBB","account_number":"1","account_type":"ZWYKŁY","value_pln":5000.0,"position_weight_pct":5.0},
            ],
        }

    def test_uses_private_cash_reserve(self):
        save_user_cash_reserve_pct(self.conn, 2, 27)
        result = build_web_capital_plan(self.conn, user_id=2, portfolio=self.portfolio())
        self.assertEqual(result["reserve_pct"], 27.0)
        self.assertAlmostEqual(result["reserve_pln"], 2700.0)
        self.assertAlmostEqual(result["deployable_pln"], 7300.0)

    def test_overweight_position_receives_no_allocation(self):
        save_user_cash_reserve_pct(self.conn, 2, 10)
        result = build_web_capital_plan(self.conn, user_id=2, portfolio=self.portfolio())
        rows = {row["ticker"]: row for row in result["positions"]}
        self.assertEqual(rows["AAA"]["status"], "PRZEWAŻONA")
        self.assertEqual(rows["AAA"]["planned_amount_pln"], 0.0)
        self.assertGreater(rows["BBB"]["max_add_capacity_pln"], 0.0)

    def test_plan_never_exceeds_deployable_cash(self):
        save_user_cash_reserve_pct(self.conn, 2, 25)
        result = build_web_capital_plan(self.conn, user_id=2, portfolio=self.portfolio())
        self.assertLessEqual(result["planned_pln"], result["deployable_pln"] + 1e-9)
        self.assertGreaterEqual(result["remaining_pln"], 0.0)

    def test_plan_is_explicitly_read_only(self):
        result = build_web_capital_plan(self.conn, user_id=2, portfolio=self.portfolio())
        self.assertTrue(result["read_only"])
        self.assertTrue(result["informational_only"])
        self.assertFalse(result["creates_orders"])
        self.assertFalse(result["changes_decisions"])
        self.assertEqual(result["allocation_mode"], "CAPACITY_ONLY")


if __name__ == "__main__":
    unittest.main()
