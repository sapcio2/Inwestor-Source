from __future__ import annotations

import sqlite3
import unittest

from app.database.db import init_schema
from app.decision.intelligent_portfolio import (
    build_intelligent_portfolio,
    save_intelligent_plan,
)


class IntelligentPortfolioTests(unittest.TestCase):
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

    def test_build_plan(self):
        result = build_intelligent_portfolio(self.conn, 10000)
        self.assertEqual(len(result["priorities"]), 1)
        self.assertEqual(result["priorities"][0]["ticker"], "ABC")
        self.assertIn(
            result["priorities"][0]["action"],
            {
                "KUP W TRANSZACH",
                "USTAW LIMIT",
                "TRZYMAJ / OBSERWUJ",
                "CZEKAJ",
                "UZUPEŁNIJ DANE",
                "NIE ZWIĘKSZAJ",
            },
        )

    def test_save_plan(self):
        result = build_intelligent_portfolio(self.conn, 10000)
        plan_id = save_intelligent_plan(self.conn, result)
        self.assertGreater(plan_id, 0)


if __name__ == "__main__":
    unittest.main()
