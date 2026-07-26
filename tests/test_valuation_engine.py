from __future__ import annotations

import sqlite3
import unittest

from app.database.db import init_schema
from app.decision.valuation_engine import (
    save_valuation,
    value_company,
    valuation_history,
)


class ValuationEngineTests(unittest.TestCase):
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
            INSERT INTO company_metadata(ticker,sector,liquidity_risk,notes)
            VALUES('ABC','Przemysł','NORMALNE','')
            """
        )
        self.conn.execute(
            """
            INSERT INTO quotes(
                ticker,provider_ticker,quote_time,price,currency,source
            ) VALUES('ABC','ABC.WA','2026-01-02',20,'PLN','TEST')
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
                10,1.5,6,18,10,8,12,40,1.5,4,
                100,120,1000,80,'DOBRA','TEST'
            )
            """
        )
        self.conn.commit()

    def tearDown(self):
        self.conn.close()

    def test_value_company(self):
        result = value_company(self.conn, "ABC")
        self.assertEqual(result.ticker, "ABC")
        self.assertGreater(result.fair_value, 0)
        self.assertGreater(result.confidence, 30)
        self.assertGreaterEqual(
            sum(method.available for method in result.methods),
            3,
        )

    def test_save_history(self):
        result = value_company(self.conn, "ABC")
        valuation_id = save_valuation(self.conn, result)
        self.assertGreater(valuation_id, 0)
        rows = valuation_history(self.conn, "ABC")
        self.assertEqual(len(rows), 1)

    def test_save_valuation_updates_existing_watchlist_item(self):
        self.conn.execute(
            """
            INSERT INTO watchlist(
                ticker,
                name,
                market,
                currency,
                fair_value,
                fair_value_source
            )
            VALUES(
                'ABC',
                'ABC SA',
                'GPW',
                'PLN',
                10.0,
                'MANUAL'
            )
            """
        )
        self.conn.commit()

        result = value_company(self.conn, "ABC")
        save_valuation(self.conn, result)

        row = self.conn.execute(
            """
            SELECT
                fair_value,
                fair_value_source
            FROM watchlist
            WHERE ticker = 'ABC'
            """
        ).fetchone()

        self.assertIsNotNone(row)
        self.assertAlmostEqual(
            row["fair_value"],
            result.fair_value,
        )
        self.assertEqual(
            row["fair_value_source"],
            "VALUATION_ENGINE",
        )

    def test_save_valuation_does_not_add_watchlist_item(self):
        result = value_company(self.conn, "ABC")
        save_valuation(self.conn, result)

        row = self.conn.execute(
            """
            SELECT id
            FROM watchlist
            WHERE ticker = 'ABC'
            """
        ).fetchone()

        self.assertIsNone(row)


if __name__ == "__main__":
    unittest.main()
