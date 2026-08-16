from __future__ import annotations

import sqlite3
import unittest
from pathlib import Path

from app.backend.market_data import list_market_quotes


class WebQuotesTableRC1150bTests(unittest.TestCase):
    def setUp(self):
        self.connection = sqlite3.connect(":memory:")
        self.connection.row_factory = sqlite3.Row
        self.connection.executescript(
            """
            CREATE TABLE quotes(
                ticker TEXT PRIMARY KEY,
                provider_ticker TEXT NOT NULL DEFAULT '',
                quote_time TEXT NOT NULL,
                price REAL NOT NULL,
                currency TEXT NOT NULL,
                source TEXT NOT NULL
            );
            CREATE TABLE instruments(
                ticker TEXT PRIMARY KEY,
                ticker_full TEXT NOT NULL,
                name TEXT NOT NULL,
                market TEXT NOT NULL,
                currency TEXT NOT NULL
            );

            INSERT INTO instruments VALUES(
                '1AT','1AT.PL','Atal','GPW','PLN'
            );

            INSERT INTO quotes VALUES(
                '1AT','1AT.WA','2026-08-16T14:02:01',57.0,'PLN',
                'Yahoo Finance / yfinance'
            );
            INSERT INTO quotes VALUES(
                'ALE','ALE.WA','2026-08-16T14:02:01',46.46,'PLN',
                'Yahoo Finance / yfinance'
            );
            INSERT INTO quotes VALUES(
                'AAPL','AAPL','2026-08-15T17:49:26',305.93,'USD',
                'Yahoo Finance / yfinance'
            );
            """
        )

    def tearDown(self):
        self.connection.close()

    def test_service_lists_all_quotes_without_hiding_unmatched(self):
        result = list_market_quotes(self.connection)
        self.assertEqual(result["total"], 3)
        self.assertEqual(
            [row["ticker"] for row in result["items"]],
            ["1AT", "AAPL", "ALE"],
        )

    def test_instrument_name_and_market_are_preferred(self):
        items = {
            row["ticker"]: row
            for row in list_market_quotes(self.connection)["items"]
        }
        self.assertEqual(items["1AT"]["name"], "Atal")
        self.assertEqual(items["1AT"]["market"], "GPW")

    def test_market_fallback_handles_unmatched_gpw_and_usa(self):
        items = {
            row["ticker"]: row
            for row in list_market_quotes(self.connection)["items"]
        }
        self.assertEqual(items["ALE"]["market"], "GPW")
        self.assertEqual(items["AAPL"]["market"], "USA")
        self.assertEqual(items["ALE"]["name"], "")
        self.assertEqual(items["AAPL"]["name"], "")

    def test_backend_route_and_api_contract_are_exposed(self):
        route = Path("app/backend/routes/market_data.py").read_text(
            encoding="utf-8"
        )
        deps = Path("app/backend/dependencies.py").read_text(encoding="utf-8")
        internal = Path("app/api/internal.py").read_text(encoding="utf-8")
        self.assertIn('operation_id="market_data.quotes"', route)
        self.assertIn('"/quotes"', route)
        self.assertIn("api.market_data_quotes()", route)
        self.assertIn("def market_data_quotes(", deps)
        self.assertIn("def market_data_quotes(", internal)

    def test_frontend_has_table_search_and_filter(self):
        index = Path("app/frontend/index.html").read_text(encoding="utf-8")
        api = Path("app/frontend/api.js").read_text(encoding="utf-8")
        app = Path("app/frontend/app.js").read_text(encoding="utf-8")
        module = Path("app/frontend/market_data.js").read_text(encoding="utf-8")

        self.assertIn('id="market-data-quotes-search"', index)
        self.assertIn('id="market-data-quotes-market"', index)
        self.assertIn('id="market-data-quotes-body"', index)
        for heading in (
            "Ticker", "Spółka", "Rynek", "Kurs", "Waluta",
            "Ostatnie notowanie", "Źródło",
        ):
            self.assertIn(heading, index)

        self.assertIn(
            'requestJson("/api/v1/market-data/quotes")',
            api,
        )
        self.assertIn("getMarketDataQuotes", app)
        self.assertIn("getQuotes: getMarketDataQuotes", app)
        self.assertIn("async loadQuotes()", module)
        self.assertIn("visibleQuotes()", module)
        self.assertIn("renderQuotes()", module)

    def test_existing_refresh_center_remains(self):
        index = Path("app/frontend/index.html").read_text(encoding="utf-8")
        for marker in (
            'data-market-refresh="ALL"',
            'data-market-refresh="GPW"',
            'data-market-refresh="USA"',
            "market-data-status",
            "market-data-result",
        ):
            self.assertIn(marker, index)


if __name__ == "__main__":
    unittest.main()
