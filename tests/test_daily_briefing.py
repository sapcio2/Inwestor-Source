from __future__ import annotations

import sqlite3
import unittest

from app.database.db import init_schema
from app.decision.daily_briefing import (
    build_daily_briefing,
    save_daily_briefing,
)


class DailyBriefingTests(unittest.TestCase):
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
            ) VALUES(
                '1','2026-01-01','BUY','ABC',10,20,200,0,
                '1','ZWYKŁY','test.csv',''
            )
            """
        )
        self.conn.execute(
            """
            INSERT INTO quotes(
                ticker,provider_ticker,quote_time,price,currency,source
            ) VALUES('ABC','ABC.WA','2026-01-02',21,'PLN','TEST')
            """
        )
        self.conn.execute(
            """
            INSERT INTO company_metadata(ticker,sector,liquidity_risk,notes)
            VALUES('ABC','Test','NORMALNE','')
            """
        )
        self.conn.execute(
            """
            INSERT INTO watchlist(
                ticker,name,market,currency,buy1,buy2,buy3,
                stop_loss,take_profit,target_weight,notes,enabled
            ) VALUES(
                'ABC','ABC SA','GPW','PLN',22,20,18,16,30,12,'',1
            )
            """
        )
        self.conn.commit()

    def tearDown(self):
        self.conn.close()

    def test_build_briefing(self):
        result = build_daily_briefing(self.conn, 10000)
        self.assertIn("day_decision", result)
        self.assertEqual(len(result["priorities"]), 1)
        self.assertEqual(result["priorities"][0]["ticker"], "ABC")

    def test_save_briefing(self):
        result = build_daily_briefing(self.conn, 10000)
        briefing_id = save_daily_briefing(self.conn, result)
        self.assertGreater(briefing_id, 0)


if __name__ == "__main__":
    unittest.main()
