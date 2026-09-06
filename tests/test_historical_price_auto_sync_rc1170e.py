from __future__ import annotations

from datetime import datetime, timezone
import sqlite3
import unittest
from unittest.mock import patch

from app.services.historical_prices import ensure_price_history_table
from app.services.historical_price_auto_sync import (
    historical_price_targets,
    update_instrument_histories_incremental,
)


class HistoricalPriceAutoSyncRC1170eTests(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(":memory:")
        self.db.row_factory = sqlite3.Row
        self.db.executescript(
            """
            CREATE TABLE instruments(
                ticker TEXT PRIMARY KEY,
                ticker_full TEXT NOT NULL,
                name TEXT NOT NULL,
                market TEXT NOT NULL,
                currency TEXT NOT NULL
            );
            CREATE TABLE trades(
                id INTEGER PRIMARY KEY,
                side TEXT NOT NULL,
                ticker TEXT NOT NULL,
                quantity REAL NOT NULL
            );
            CREATE TABLE trade_owners(
                trade_id INTEGER PRIMARY KEY,
                user_id INTEGER NOT NULL
            );
            CREATE TABLE watchlist(
                id INTEGER PRIMARY KEY,
                ticker TEXT NOT NULL,
                market TEXT NOT NULL,
                group_name TEXT NOT NULL DEFAULT ''
            );
            CREATE TABLE user_watchlist_settings(
                user_id INTEGER NOT NULL,
                watchlist_id INTEGER NOT NULL,
                enabled INTEGER NOT NULL DEFAULT 1,
                group_name TEXT NOT NULL DEFAULT '',
                PRIMARY KEY(user_id,watchlist_id)
            );
            """
        )
        self.db.executemany(
            "INSERT INTO instruments(ticker,ticker_full,name,market,currency) "
            "VALUES(?,?,?,?,?)",
            [
                ("PZU", "PZU.PL", "PZU", "GPW", "PLN"),
                ("NVDA", "NVDA.US", "Nvidia", "USA", "USD"),
                ("MSFT", "MSFT.US", "Microsoft", "USA", "USD"),
            ],
        )
        self.db.commit()

    def tearDown(self):
        self.db.close()

    def test_targets_use_positive_owned_positions_plus_wig20_mwig40(self):
        self.db.executemany(
            "INSERT INTO trades(id,side,ticker,quantity) VALUES(?,?,?,?)",
            [
                (1, "BUY", "PZU", 50),
                (2, "SELL", "PZU", 10),
                (3, "BUY", "NVDA", 2),
                (4, "SELL", "NVDA", 2),
            ],
        )
        self.db.executemany(
            "INSERT INTO trade_owners(trade_id,user_id) VALUES(?,?)",
            [(1, 1), (2, 1), (3, 2), (4, 2)],
        )
        self.db.execute(
            "INSERT INTO watchlist(id,ticker,market,group_name) "
            "VALUES(10,'PZU','GPW','WIG20')"
        )
        self.db.execute(
            "INSERT INTO user_watchlist_settings("
            "user_id,watchlist_id,enabled,group_name"
            ") VALUES(1,10,1,'WIG20')"
        )
        self.db.commit()

        targets = historical_price_targets(self.db)
        self.assertEqual(
            [(x["market"], x["ticker"], x["sources"]) for x in targets],
            [("GPW", "PZU", ["PORTFOLIO", "WATCHLIST"])],
        )

    def test_new_target_uses_5y_and_existing_target_uses_1y(self):
        self.db.execute(
            "INSERT INTO watchlist(id,ticker,market,group_name) "
            "VALUES(10,'PZU','GPW','WIG20')"
        )
        self.db.execute(
            "INSERT INTO user_watchlist_settings("
            "user_id,watchlist_id,enabled,group_name"
            ") VALUES(1,10,1,'WIG20')"
        )
        self.db.commit()

        calls = []

        def fake_sync(connection, *, ticker, market="", period="5y"):
            calls.append((market, ticker, period))
            ensure_price_history_table(connection)
            connection.execute(
                """
                INSERT INTO instrument_price_history(
                    market,ticker,provider_ticker,price_date,close_price,
                    currency,source,updated_at
                ) VALUES(?,?,?,?,?,?,?,?)
                ON CONFLICT(market,ticker,price_date) DO UPDATE SET
                    updated_at=excluded.updated_at
                """,
                (
                    market, ticker, ticker, "2026-08-17", 100.0, "USD",
                    "TEST", "2026-08-18T10:00:00+00:00",
                ),
            )
            connection.commit()
            return {"fetched_count": 1, "saved_count": 1}

        with patch(
            "app.services.historical_price_auto_sync.sync_instrument_history",
            side_effect=fake_sync,
        ):
            first = update_instrument_histories_incremental(
                self.db,
                now=datetime(2026, 8, 18, 12, tzinfo=timezone.utc),
            )

        self.assertEqual(calls, [("GPW", "PZU", "5y")])
        self.assertEqual(first["synced"], 1)
        self.assertEqual(first["initial_5y"], 1)
        self.assertEqual(first["new_rows"], 1)

        # Make the existing row look stale so the next day's refresh uses 1y.
        self.db.execute(
            "UPDATE instrument_price_history SET updated_at='2026-08-18T10:00:00+00:00'"
        )
        self.db.commit()
        calls.clear()

        with patch(
            "app.services.historical_price_auto_sync.sync_instrument_history",
            side_effect=fake_sync,
        ):
            second = update_instrument_histories_incremental(
                self.db,
                now=datetime(2026, 8, 19, 12, tzinfo=timezone.utc),
            )

        self.assertEqual(calls, [("GPW", "PZU", "1y")])
        self.assertEqual(second["incremental_1y"], 1)

    def test_same_day_history_is_skipped_without_provider_call(self):
        # Complete OHLC history synced today still skips the provider.
        # Close-only history is intentionally refreshed once for OHLC enrichment.
        import sqlite3

        now = datetime(2026, 1, 15, 12, 0, tzinfo=timezone.utc)
        connection = sqlite3.connect(":memory:")
        try:
            connection.execute(
                "CREATE TABLE instrument_price_history ("
                "market TEXT NOT NULL,"
                "ticker TEXT NOT NULL,"
                "provider_ticker TEXT NOT NULL,"
                "price_date TEXT NOT NULL,"
                "open_price REAL,"
                "high_price REAL,"
                "low_price REAL,"
                "close_price REAL NOT NULL,"
                "currency TEXT NOT NULL DEFAULT '',"
                "source TEXT NOT NULL DEFAULT 'YAHOO_FINANCE',"
                "updated_at TEXT NOT NULL,"
                "PRIMARY KEY (market,ticker,price_date)"
                ")"
            )
            connection.execute(
                "INSERT INTO instrument_price_history("
                "market,ticker,provider_ticker,price_date,"
                "open_price,high_price,low_price,close_price,"
                "currency,source,updated_at"
                ") VALUES(?,?,?,?,?,?,?,?,?,?,?)",
                (
                    "GPW", "PZU", "PZU.WA", "2026-01-14",
                    50.0, 52.0, 49.0, 51.0,
                    "PLN", "YAHOO_FINANCE", now.isoformat(timespec="seconds"),
                ),
            )
            connection.commit()

            with patch(
                "app.services.historical_price_auto_sync.historical_price_targets",
                return_value=[
                    {"market": "GPW", "ticker": "PZU", "sources": ["PORTFOLIO"]}
                ],
            ), patch(
                "app.services.historical_price_auto_sync.sync_instrument_history"
            ) as sync:
                result = update_instrument_histories_incremental(
                    connection,
                    now=now,
                )

            sync.assert_not_called()
            self.assertEqual(result["targets"], 1)
            self.assertEqual(result["synced"], 0)
            self.assertEqual(result["skipped_current"], 1)
            self.assertEqual(result["failed"], 0)
        finally:
            connection.close()

    def test_one_failed_ticker_does_not_stop_next_target(self):
        self.db.executemany(
            "INSERT INTO watchlist(id,ticker,market,group_name) VALUES(?,?,?,?)",
            [(10, "PZU", "GPW", "WIG20"), (11, "NVDA", "GPW", "mWIG40")],
        )
        self.db.executemany(
            "INSERT INTO user_watchlist_settings("
            "user_id,watchlist_id,enabled,group_name"
            ") VALUES(?,?,1,?)",
            [(1, 10, "WIG20"), (1, 11, "mWIG40")],
        )
        self.db.commit()

        def fake_sync(connection, *, ticker, market="", period="5y"):
            if ticker == "PZU":
                raise RuntimeError("temporary provider error")
            ensure_price_history_table(connection)
            connection.execute(
                """
                INSERT INTO instrument_price_history(
                    market,ticker,provider_ticker,price_date,close_price,
                    currency,source,updated_at
                ) VALUES(?,?,?,?,?,?,?,?)
                """,
                (
                    market, ticker, ticker, "2026-08-17", 200.0, "USD",
                    "TEST", "2026-08-18T10:00:00+00:00",
                ),
            )
            connection.commit()
            return {"fetched_count": 1, "saved_count": 1}

        with patch(
            "app.services.historical_price_auto_sync.sync_instrument_history",
            side_effect=fake_sync,
        ):
            result = update_instrument_histories_incremental(
                self.db,
                now=datetime(2026, 8, 18, 12, tzinfo=timezone.utc),
            )

        self.assertEqual(result["status"], "partial")
        self.assertEqual(result["failed"], 1)
        self.assertEqual(result["synced"], 1)
        self.assertEqual(result["errors"][0]["ticker"], "PZU")


if __name__ == "__main__":
    unittest.main()
