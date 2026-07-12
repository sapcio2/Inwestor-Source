from __future__ import annotations

import sqlite3
import unittest

from app.database.db import init_schema
from app.decision.opportunity_scanner import scan_opportunities


class OpportunityScannerTests(unittest.TestCase):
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
            INSERT INTO watchlist(
                ticker,name,market,currency,buy1,buy2,buy3,
                stop_loss,take_profit,target_weight,notes,enabled
            ) VALUES('ABC','ABC SA','GPW','PLN',22,20,18,16,30,8,'',1)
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
            INSERT INTO scanner_results(
                ticker,name,market,currency,provider_ticker,scan_time,price,
                ema20,ema50,ema200,rsi,macd,macd_signal,atr,volume_ratio,
                support,resistance,distance_support_pct,
                upside_resistance_pct,trend,score,scan_signal
            ) VALUES(
                'ABC','ABC SA','GPW','PLN','ABC.WA','2026-01-02',21,
                20,19,18,50,1,0.8,1,1.2,20,27,5,28,'WZROSTOWY',80,'KUP'
            )
            """
        )
        self.conn.execute(
            """
            INSERT INTO fundamentals(
                ticker,name,market,currency,provider_ticker,updated_at,
                pe,pb,ev_ebitda,roe,net_margin,revenue_growth,
                earnings_growth,debt_to_equity,current_ratio,
                dividend_yield,free_cash_flow,operating_cash_flow,
                market_cap,fundamental_score,fundamental_rating,source
            ) VALUES(
                'ABC','ABC SA','GPW','PLN','ABC.WA','2026-01-02',
                11,1.5,7,18,10,10,12,40,1.5,4,
                100,120,1000,82,'DOBRA','TEST'
            )
            """
        )
        self.conn.commit()

    def tearDown(self):
        self.conn.close()

    def test_scan_contains_watchlist_company(self):
        result = scan_opportunities(self.conn)
        self.assertEqual(result["count"], 1)
        row = result["rows"][0]
        self.assertEqual(row["ticker"], "ABC")
        self.assertTrue(row["in_watchlist"])
        self.assertGreater(row["opportunity_score"], 50)
        self.assertIn(
            row["category"],
            {
                "OKAZJA TERAZ",
                "BLISKO OKAZJI",
                "OBSERWUJ",
            },
        )


if __name__ == "__main__":
    unittest.main()
