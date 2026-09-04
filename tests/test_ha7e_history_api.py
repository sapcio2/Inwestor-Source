
import sqlite3
import unittest
from types import SimpleNamespace

from fastapi import HTTPException

from app.backend.routes.home_assistant import home_assistant_price_history


class _FakeApi:
    def __init__(self, connection):
        self.connection = connection

    def home_assistant_source_user_id(self, reader_user_id):
        self.reader_user_id = reader_user_id
        return 1

    def portfolio_summary(self, *, user_id):
        self.source_user_id = user_id
        return {
            "positions": [
                {
                    "ticker": "ATG",
                    "ticker_full": "ATG.PL",
                    "name": "ATM",
                    "market": "GPW",
                    "currency": "PLN",
                },
                {
                    "ticker": "GOOGC",
                    "ticker_full": "GOOGC.US",
                    "name": "Alphabet",
                    "market": "USA",
                    "currency": "USD",
                },
            ]
        }


    def watchlist_items(self, *, enabled_only=True, user_id=None):
        return []

class HA7eHistoryApiTests(unittest.TestCase):
    def setUp(self):
        self.connection = sqlite3.connect(":memory:")
        self.connection.execute(
            """
            CREATE TABLE instrument_price_history (
                market TEXT NOT NULL,
                ticker TEXT NOT NULL,
                provider_ticker TEXT NOT NULL,
                price_date TEXT NOT NULL,
                close_price REAL NOT NULL,
                currency TEXT NOT NULL DEFAULT '',
                source TEXT NOT NULL DEFAULT 'YAHOO_FINANCE',
                updated_at TEXT NOT NULL,
                PRIMARY KEY (market, ticker, price_date)
            )
            """
        )
        rows = [
            ("GPW", "ATG", "ATG.WA", "2026-06-01", 3.10, "PLN", "YAHOO_FINANCE", "x"),
            ("GPW", "ATG", "ATG.WA", "2026-07-15", 3.40, "PLN", "YAHOO_FINANCE", "x"),
            ("GPW", "ATG", "ATG.WA", "2026-08-20", 3.55, "PLN", "YAHOO_FINANCE", "x"),
            ("GPW", "ATG", "ATG.WA", "2026-08-29", 3.68, "PLN", "YAHOO_FINANCE", "x"),
        ]
        self.connection.executemany(
            "INSERT INTO instrument_price_history VALUES(?,?,?,?,?,?,?,?)",
            rows,
        )
        self.connection.commit()
        self.api = _FakeApi(self.connection)
        self.identity = SimpleNamespace(user={"id": 4})

    def tearDown(self):
        self.connection.close()

    def test_reads_shared_portfolio_instrument_by_display_ticker(self):
        result = home_assistant_price_history(
            ticker="ATG.PL",
            market="GPW",
            period="1m",
            identity=self.identity,
            api=self.api,
        )
        self.assertEqual(result["foundation"], "HA7e")
        self.assertTrue(result["read_only"])
        self.assertEqual(result["reader_user_id"], 4)
        self.assertEqual(result["source_user_id"], 1)
        self.assertEqual(result["ticker"], "ATG.PL")
        self.assertEqual(result["market"], "GPW")
        self.assertEqual(result["source"], "LOCAL_INSTRUMENT_PRICE_HISTORY")
        self.assertEqual(result["items"][-1], {"date": "2026-08-29", "close": 3.68})
        self.assertEqual(result["count"], 2)

    def test_rejects_instrument_outside_shared_portfolio(self):
        with self.assertRaises(HTTPException) as ctx:
            home_assistant_price_history(
                ticker="XYZ.PL",
                market="GPW",
                period="1y",
                identity=self.identity,
                api=self.api,
            )
        self.assertEqual(ctx.exception.status_code, 404)

    def test_rejects_unsupported_period(self):
        with self.assertRaises(HTTPException) as ctx:
            home_assistant_price_history(
                ticker="ATG.PL",
                market="GPW",
                period="2d",
                identity=self.identity,
                api=self.api,
            )
        self.assertEqual(ctx.exception.status_code, 422)

    def test_does_not_require_history_table(self):
        connection = sqlite3.connect(":memory:")
        try:
            result = home_assistant_price_history(
                ticker="ATG.PL",
                market="GPW",
                period="1y",
                identity=self.identity,
                api=_FakeApi(connection),
            )
        finally:
            connection.close()
        self.assertEqual(result["items"], [])
        self.assertEqual(result["count"], 0)


if __name__ == "__main__":
    unittest.main()
