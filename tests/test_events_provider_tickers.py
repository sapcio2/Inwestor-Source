from __future__ import annotations

import sqlite3
import unittest

from app.database.db import init_schema
from app.market.provider_tickers import resolve_provider_ticker
from app.services.events_center import tracked_tickers


class ProviderTickerTests(unittest.TestCase):
    def test_suffix_mapping(self):
        self.assertEqual(resolve_provider_ticker("DNP", "DNP.PL", "GPW"), "DNP.WA")
        self.assertEqual(resolve_provider_ticker("MSFT", "MSFT.US", "USA"), "MSFT")
        self.assertEqual(resolve_provider_ticker("BRK.B", "", "USA"), "BRK-B")
        self.assertEqual(resolve_provider_ticker("BF.B", "", "USA"), "BF-B")
        self.assertEqual(resolve_provider_ticker("CEBS", "CEBS.DE", "GERMANY"), "CEBS.DE")
        self.assertEqual(resolve_provider_ticker("ABC", "", "GPW"), "ABC.WA")
        self.assertEqual(
            resolve_provider_ticker("GOOGC", "GOOGC.US", "USA"),
            "GOOG",
        )
        self.assertEqual(
            resolve_provider_ticker("GOOGC", "", "USA"),
            "GOOG",
        )

    def test_tracked_tickers_does_not_require_provider_column(self):
        connection = sqlite3.connect(":memory:")
        connection.row_factory = sqlite3.Row
        init_schema(connection)

        connection.execute(
            """
            INSERT INTO instruments(ticker,ticker_full,name,market,currency)
            VALUES('DNP','DNP.PL','Dino Polska','GPW','PLN')
            """
        )
        connection.execute(
            """
            INSERT INTO trades(
                xtb_id,trade_time,side,ticker,quantity,price,amount,fee,
                account_number,account_type,source_file,comment
            ) VALUES(
                '1','2026-01-01','BUY','DNP',10,20,200,0,
                '1','ZWYKŁY','test.csv',''
            )
            """
        )
        connection.commit()

        rows = tracked_tickers(connection)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["ticker"], "DNP")
        self.assertEqual(rows[0]["provider_ticker"], "DNP.WA")
        connection.close()


if __name__ == "__main__":
    unittest.main()
