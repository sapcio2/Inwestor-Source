import sqlite3
import unittest
from unittest.mock import patch

from app.market.quotes import load_quote_targets, refresh_all


class QuoteTargetsTest(unittest.TestCase):
    def setUp(self):
        self.connection = sqlite3.connect(":memory:")
        self.connection.row_factory = sqlite3.Row
        self.connection.executescript(
            """
            CREATE TABLE instruments (
                ticker TEXT PRIMARY KEY,
                ticker_full TEXT NOT NULL,
                name TEXT NOT NULL,
                market TEXT NOT NULL,
                currency TEXT NOT NULL
            );

            CREATE TABLE watchlist (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                ticker TEXT NOT NULL UNIQUE,
                name TEXT NOT NULL DEFAULT '',
                market TEXT NOT NULL DEFAULT '',
                currency TEXT NOT NULL DEFAULT '',
                enabled INTEGER NOT NULL DEFAULT 1
            );
            """
        )

    def tearDown(self):
        self.connection.close()

    def test_returns_portfolio_and_watchlist_only_tickers(self):
        self.connection.execute(
            """
            INSERT INTO instruments(
                ticker,
                ticker_full,
                name,
                market,
                currency
            )
            VALUES(
                'DNP',
                'DNP.PL',
                'Dino Polska',
                'GPW',
                'PLN'
            )
            """
        )

        self.connection.execute(
            """
            INSERT INTO watchlist(
                ticker,
                name,
                market,
                currency,
                enabled
            )
            VALUES(
                'KGH',
                'KGHM',
                'GPW',
                'PLN',
                1
            )
            """
        )

        rows = load_quote_targets(self.connection)

        self.assertEqual(
            [row["ticker"] for row in rows],
            ["DNP", "KGH"],
        )
        self.assertEqual(rows[0]["ticker_full"], "DNP.PL")
        self.assertEqual(rows[1]["ticker_full"], "")

    def test_instrument_has_priority_over_duplicate_watchlist_row(self):
        self.connection.execute(
            """
            INSERT INTO instruments(
                ticker,
                ticker_full,
                name,
                market,
                currency
            )
            VALUES(
                'DNP',
                'DNP.PL',
                'Dino Polska',
                'GPW',
                'PLN'
            )
            """
        )

        self.connection.execute(
            """
            INSERT INTO watchlist(
                ticker,
                name,
                market,
                currency,
                enabled
            )
            VALUES(
                'DNP',
                'Dino Watchlist',
                'USA',
                'USD',
                1
            )
            """
        )

        rows = load_quote_targets(self.connection)

        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["ticker"], "DNP")
        self.assertEqual(rows[0]["ticker_full"], "DNP.PL")
        self.assertEqual(rows[0]["market"], "GPW")
        self.assertEqual(rows[0]["currency"], "PLN")

    def test_ignores_disabled_watchlist_rows(self):
        self.connection.execute(
            """
            INSERT INTO watchlist(
                ticker,
                name,
                market,
                currency,
                enabled
            )
            VALUES(
                'KGH',
                'KGHM',
                'GPW',
                'PLN',
                0
            )
            """
        )

        rows = load_quote_targets(self.connection)

        self.assertEqual(rows, [])


    def test_refresh_all_updates_watchlist_only_ticker(self):
        self.connection.executescript(
            """
            CREATE TABLE quotes (
                ticker TEXT PRIMARY KEY,
                provider_ticker TEXT NOT NULL DEFAULT '',
                quote_time TEXT NOT NULL,
                price REAL NOT NULL,
                currency TEXT NOT NULL,
                source TEXT NOT NULL
            );

            CREATE TABLE fx_rates (
                pair TEXT PRIMARY KEY,
                quote_time TEXT NOT NULL,
                rate REAL NOT NULL,
                source TEXT NOT NULL
            );

            INSERT INTO instruments(
                ticker,
                ticker_full,
                name,
                market,
                currency
            )
            VALUES(
                'DNP',
                'DNP.PL',
                'Dino Polska',
                'GPW',
                'PLN'
            );

            INSERT INTO watchlist(
                ticker,
                name,
                market,
                currency,
                enabled
            )
            VALUES(
                'KGH',
                'KGHM',
                'GPW',
                'PLN',
                1
            );
            """
        )

        prices = {
            "DNP.WA": 30.50,
            "KGH.WA": 101.25,
            "PLN=X": 3.95,
            "EURPLN=X": 4.28,
        }

        with patch(
            "app.market.quotes.latest_price",
            side_effect=lambda symbol: prices.get(symbol),
        ) as mocked_latest_price:
            result = refresh_all(self.connection)

        rows = self.connection.execute(
            """
            SELECT
                ticker,
                provider_ticker,
                price,
                currency,
                source
            FROM quotes
            ORDER BY ticker
            """
        ).fetchall()

        self.assertEqual(result["updated"], 2)
        self.assertEqual(result["failed"], [])

        self.assertEqual(
            [row["ticker"] for row in rows],
            ["DNP", "KGH"],
        )

        self.assertEqual(rows[0]["provider_ticker"], "DNP.WA")
        self.assertEqual(rows[0]["price"], 30.50)
        self.assertEqual(rows[0]["currency"], "PLN")

        self.assertEqual(rows[1]["provider_ticker"], "KGH.WA")
        self.assertEqual(rows[1]["price"], 101.25)
        self.assertEqual(rows[1]["currency"], "PLN")

        self.assertEqual(
            rows[1]["source"],
            "Yahoo Finance / yfinance",
        )

        requested_symbols = [
            call.args[0]
            for call in mocked_latest_price.call_args_list
        ]

        self.assertEqual(
            requested_symbols,
            [
                "DNP.WA",
                "KGH.WA",
                "PLN=X",
                "EURPLN=X",
            ],
        )


if __name__ == "__main__":
    unittest.main()
