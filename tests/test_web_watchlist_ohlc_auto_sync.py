from __future__ import annotations

from datetime import datetime, timezone
import sqlite3
import unittest
from unittest.mock import patch

from app.services.historical_price_auto_sync import (
    _history_state,
    _needs_ohlc_enrichment,
    update_instrument_histories_incremental,
)
from app.services.historical_prices import ensure_price_history_table


class WatchlistOhlcAutoSyncTests(unittest.TestCase):
    def setUp(self):
        self.connection = sqlite3.connect(":memory:")
        ensure_price_history_table(self.connection)
        self.connection.execute(
            "CREATE TABLE watchlist (id INTEGER PRIMARY KEY, market TEXT, ticker TEXT)"
        )
        self.connection.execute(
            "CREATE TABLE user_watchlist_settings ("
            "user_id INTEGER, watchlist_id INTEGER, enabled INTEGER)"
        )
        self.connection.execute(
            "INSERT INTO watchlist(id,market,ticker) VALUES(1,'GPW','ACP')"
        )
        self.connection.execute(
            "INSERT INTO user_watchlist_settings(user_id,watchlist_id,enabled) "
            "VALUES(1,1,1)"
        )
        self.connection.commit()

    def tearDown(self):
        self.connection.close()

    def _insert_close_only(self, updated_at="2026-09-05T10:00:00+00:00"):
        self.connection.execute(
            "INSERT INTO instrument_price_history("
            "market,ticker,provider_ticker,price_date,close_price,currency,source,updated_at"
            ") VALUES(?,?,?,?,?,?,?,?)",
            ("GPW","ACP","ACP.WA","2026-09-04",220.0,"PLN","YAHOO_FINANCE",updated_at),
        )
        self.connection.commit()

    def test_close_only_history_needs_ohlc_enrichment(self):
        self._insert_close_only()
        state = _history_state(self.connection, market="GPW", ticker="ACP")
        self.assertEqual(state["row_count"], 1)
        self.assertEqual(state["ohlc_row_count"], 0)
        self.assertTrue(_needs_ohlc_enrichment(state))

    def test_existing_close_only_uses_1y_even_when_synced_today(self):
        self._insert_close_only("2026-09-05T10:00:00+00:00")

        def fake_sync(connection, *, ticker, market="", period="5y"):
            self.assertEqual(period, "1y")
            connection.execute(
                "UPDATE instrument_price_history "
                "SET open_price=219, high_price=223, low_price=218, "
                "updated_at='2026-09-05T12:00:00+00:00' "
                "WHERE market='GPW' AND ticker='ACP'"
            )
            connection.commit()
            return {"fetched_count": 250, "saved_count": 250}

        with patch(
            "app.services.historical_price_auto_sync.sync_instrument_history",
            side_effect=fake_sync,
        ):
            result = update_instrument_histories_incremental(
                self.connection,
                now=datetime(2026, 9, 5, 12, 0, tzinfo=timezone.utc),
            )

        self.assertEqual(result["synced"], 1)
        self.assertEqual(result["skipped_current"], 0)
        self.assertEqual(result["incremental_1y"], 1)
        self.assertEqual(result["ohlc_enrichment_1y"], 1)

    def test_complete_ohlc_preserves_same_day_skip(self):
        self.connection.execute(
            "INSERT INTO instrument_price_history("
            "market,ticker,provider_ticker,price_date,"
            "open_price,high_price,low_price,close_price,currency,source,updated_at"
            ") VALUES(?,?,?,?,?,?,?,?,?,?,?)",
            ("GPW","ACP","ACP.WA","2026-09-04",219,223,218,220,
             "PLN","YAHOO_FINANCE","2026-09-05T10:00:00+00:00"),
        )
        self.connection.commit()

        with patch(
            "app.services.historical_price_auto_sync.sync_instrument_history"
        ) as mocked:
            result = update_instrument_histories_incremental(
                self.connection,
                now=datetime(2026, 9, 5, 12, 0, tzinfo=timezone.utc),
            )

        mocked.assert_not_called()
        self.assertEqual(result["skipped_current"], 1)
        self.assertEqual(result["ohlc_enrichment_1y"], 0)


if __name__ == "__main__":
    unittest.main()
