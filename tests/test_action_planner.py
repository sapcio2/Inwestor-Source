from __future__ import annotations

import sqlite3
import unittest

from app.database.db import init_schema
from app.decision.action_planner import (
    build_action_plan,
    create_decision,
    decision_history,
)


class ActionPlannerTests(unittest.TestCase):
    def setUp(self):
        self.conn = sqlite3.connect(":memory:")
        self.conn.row_factory = sqlite3.Row
        init_schema(self.conn)
        self.conn.execute(
            """
            INSERT INTO instruments(ticker,ticker_full,name,market,currency)
            VALUES('ABC','ABC.PL','ABC SA','GPW','PLN')
            """
        )
        self.conn.execute(
            """
            INSERT INTO trades(
                xtb_id,trade_time,side,ticker,quantity,price,amount,fee,
                account_number,account_type,source_file,comment
            ) VALUES('1','2026-01-01','BUY','ABC',10,20,200,0,
                     '1','ZWYKŁY','test.csv','')
            """
        )
        self.conn.execute(
            """
            INSERT INTO quotes(
                ticker,provider_ticker,quote_time,price,currency,source
            ) VALUES('ABC','ABC.WA','2026-01-02',22,'PLN','TEST')
            """
        )
        self.conn.execute(
            """
            INSERT INTO company_metadata(ticker,sector,liquidity_risk,notes)
            VALUES('ABC','Test','NORMALNE','')
            """
        )
        self.conn.commit()

    def tearDown(self):
        self.conn.close()

    def test_plan_contains_position(self):
        result = build_action_plan(self.conn)
        self.assertEqual(len(result["positions"]), 1)
        self.assertEqual(result["positions"][0]["ticker"], "ABC")

    def test_decision_history(self):
        decision_id = create_decision(
            self.conn,
            ticker="ABC",
            company_name="ABC SA",
            action="OBSERWUJ",
            status="PLANOWANA",
            planned_shares=10,
            planned_price=22,
            target_price=30,
            stop_price=18,
            engine_score=70,
            confidence=60,
            reason="Test",
            note="",
        )
        self.assertGreater(decision_id, 0)
        rows = decision_history(self.conn)
        self.assertEqual(len(rows), 1)


if __name__ == "__main__":
    unittest.main()
