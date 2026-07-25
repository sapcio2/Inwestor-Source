import sqlite3
import unittest

from app.market.quotes import load_quote_targets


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


if __name__ == "__main__":
    unittest.main()
