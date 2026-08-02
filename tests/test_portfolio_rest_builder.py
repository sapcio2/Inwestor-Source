from __future__ import annotations
import sqlite3
import unittest
from app.api.internal import InwestorAPI
from app.database.db import init_schema

class PortfolioRestBuilderTests(unittest.TestCase):
    def setUp(self):
        self.conn = sqlite3.connect(":memory:")
        self.conn.row_factory = sqlite3.Row
        init_schema(self.conn)
        self.conn.execute("INSERT INTO instruments(ticker,ticker_full,name,market,currency) VALUES('ABC','ABC.PL','ABC SA','GPW','PLN')")
        self.conn.execute("""INSERT INTO trades(xtb_id,trade_time,side,ticker,quantity,price,amount,fee,account_number,account_type,source_file,comment)
                           VALUES('1','2026-01-01','BUY','ABC',100,20,-2000,0,'ACC-1','ZWYKŁY','test.csv','')""")
        self.conn.execute("INSERT INTO quotes(ticker,provider_ticker,quote_time,price,currency,source) VALUES('ABC','ABC.WA','2026-08-02T10:00:00',25,'PLN','TEST')")
        self.conn.execute("INSERT INTO company_metadata(ticker,sector,liquidity_risk,notes) VALUES('ABC','Przemysł','NORMALNE','')")
        self.conn.execute("""INSERT INTO pending_orders(created_at,account_number,account_type,ticker,side,quantity,limit_price,reserved_amount,currency,status,source,note)
                           VALUES('2026-08-02','ACC-1','ZWYKŁY','ABC','BUY',10,15,150,'PLN','ACTIVE','TEST','')""")
        self.conn.commit()
    def tearDown(self): self.conn.close()
    def test_builder(self):
        report = InwestorAPI(connection=self.conn).portfolio_summary()
        self.assertEqual(report["summary"]["value_pln"], 2500.0)
        self.assertEqual(report["summary"]["gain_pct"], 25.0)
        self.assertEqual(report["cash"]["reserved"], 150.0)
        self.assertEqual(report["allocation"]["markets"][0]["name"], "GPW")
        self.assertEqual(report["positions"][0]["cost_pln"], 2000.0)
        self.assertEqual(report["positions"][0]["position_weight_pct"], 100.0)
    def test_empty(self):
        empty = sqlite3.connect(":memory:")
        empty.row_factory = sqlite3.Row
        init_schema(empty)
        try:
            report = InwestorAPI(connection=empty).portfolio_summary()
        finally:
            empty.close()
        self.assertEqual(report["summary"]["gain_pct"], 0.0)
        self.assertEqual(report["positions"], [])
