from __future__ import annotations

import sqlite3
import unittest

from app.database.db import init_schema
from app.decision.capital_management import (
    capital_plan,
    kelly_fraction,
    save_settings,
)


class CapitalManagementTests(unittest.TestCase):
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
            ) VALUES('1','2026-01-01','BUY','ABC',100,20,2000,0,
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
        self.conn.execute(
            """
            INSERT INTO watchlist(
                ticker,name,market,currency,buy1,buy2,buy3,
                stop_loss,take_profit,target_weight,notes,enabled
            ) VALUES('ABC','ABC SA','GPW','PLN',22,20,18,19,30,12,'',1)
            """
        )
        self.conn.commit()

    def tearDown(self):
        self.conn.close()

    def test_kelly_fraction(self):
        value = kelly_fraction(0.6, 0.12, 0.08)
        self.assertGreater(value, 0)
        self.assertLessEqual(value, 1)

    def test_capital_plan_respects_cash(self):
        save_settings(
            self.conn,
            {
                "portfolio_risk_pct": 1,
                "max_position_pct": 50,
                "min_cash_reserve_pct": 25,
                "safe_kelly_multiplier": 0.25,
                "default_stop_pct": 12,
                "max_single_tranche_pct": 35,
                "ike_max_share_pct": 45,
            },
        )
        plan = capital_plan(self.conn, 10000)
        self.assertLessEqual(plan["planned"], plan["deployable"] + 0.01)
        self.assertGreaterEqual(plan["reserve"], 2500)


if __name__ == "__main__":
    unittest.main()
