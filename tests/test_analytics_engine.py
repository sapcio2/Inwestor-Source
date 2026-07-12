from __future__ import annotations

import sqlite3
import unittest

from app.database.db import init_schema
from app.decision.analytics_engine import analyze_portfolio


class AnalyticsEngineTests(unittest.TestCase):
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
            INSERT INTO fundamentals(
                ticker,name,market,currency,provider_ticker,updated_at,
                pe,pb,ev_ebitda,roe,net_margin,revenue_growth,
                earnings_growth,debt_to_equity,current_ratio,
                dividend_yield,free_cash_flow,operating_cash_flow,
                fundamental_score,fundamental_rating,source
            ) VALUES(
                'ABC','ABC SA','GPW','PLN','ABC.WA','2026-01-02',
                12,2,8,18,10,12,15,40,1.5,3,100,120,80,'DOBRA','TEST'
            )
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
                'ABC','ABC SA','GPW','PLN','ABC.WA','2026-01-02',22,
                21,20,18,52,1,0.8,1,1.4,21,27,4.8,22.7,'WZROSTOWY',78,'KUP'
            )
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

    def test_full_analysis(self):
        result = analyze_portfolio(self.conn)
        self.assertEqual(result["position_count"], 1)
        position = result["positions"][0]
        self.assertEqual(position["ticker"], "ABC")
        self.assertGreater(position["total_score"], 60)
        self.assertGreaterEqual(position["confidence"], 80)
        self.assertIn(
            position["decision"],
            {
                "DOKUPUJ ZGODNIE Z PLANEM",
                "TRZYMAJ",
                "OBSERWUJ",
                "NIE ZWIĘKSZAJ",
            },
        )

    def test_missing_data_reduces_confidence(self):
        self.conn.execute("DELETE FROM fundamentals")
        self.conn.execute("DELETE FROM scanner_results")
        self.conn.commit()
        result = analyze_portfolio(self.conn)
        self.assertLess(result["positions"][0]["confidence"], 80)


if __name__ == "__main__":
    unittest.main()
