from __future__ import annotations

import sqlite3
import unittest

from app.database.db import init_schema
from app.decision.engine import build_decision_center


class DecisionCenterTests(unittest.TestCase):
    def test_uses_ticker_field_and_returns_position(self):
        conn = sqlite3.connect(":memory:")
        conn.row_factory = sqlite3.Row
        init_schema(conn)

        conn.execute(
            """
            INSERT INTO instruments(ticker,ticker_full,name,market,currency)
            VALUES('ABC','ABC.PL','ABC SA','GPW','PLN')
            """
        )
        conn.execute(
            """
            INSERT INTO trades(
                xtb_id,trade_time,side,ticker,quantity,price,amount,fee,
                account_number,account_type,source_file,comment
            ) VALUES(
                '1','2026-01-01','BUY','ABC',10,20,200,0,
                '1','ZWYKŁY','test.csv',''
            )
            """
        )
        conn.execute(
            """
            INSERT INTO quotes(ticker,provider_ticker,quote_time,price,currency,source)
            VALUES('ABC','ABC.WA','2026-01-02',22,'PLN','TEST')
            """
        )
        conn.commit()

        result = build_decision_center(conn)

        self.assertEqual(result["position_count"], 1)
        self.assertEqual(result["positions"][0]["ticker"], "ABC")
        self.assertAlmostEqual(result["positions"][0]["value_pln"], 220.0)
        conn.close()


if __name__ == "__main__":
    unittest.main()
