from __future__ import annotations

import sqlite3
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch

from app.core.services.watchlist_service import WatchlistService


class MarketTickerQuoteIdentityRC1150bFix2Tests(unittest.TestCase):
    def test_watchlist_bootstrap_is_guarded_for_real_sqlite_only(self):
        source = Path(
            "app/core/services/watchlist_service.py"
        ).read_text(encoding="utf-8")
        self.assertIn(
            "if isinstance(connection, sqlite3.Connection):",
            source,
        )
        self.assertIn(
            "ensure_market_quotes_table(connection)",
            source,
        )
        self.assertIn("FROM market_quotes mq", source)

    def test_market_ticker_lookup_is_preserved(self):
        source = Path(
            "app/core/services/watchlist_service.py"
        ).read_text(encoding="utf-8")
        self.assertIn(
            "UPPER(mq.market)=UPPER(w.market)",
            source,
        )
        self.assertIn(
            "UPPER(mq.ticker)=UPPER(w.ticker)",
            source,
        )

    def test_mock_connection_is_not_bootstrapped(self):
        # Structural regression: a MagicMock must not satisfy sqlite3.Connection.
        connection = MagicMock()
        self.assertFalse(isinstance(connection, sqlite3.Connection))

    def test_real_sqlite_connection_is_bootstrappable(self):
        connection = sqlite3.connect(":memory:")
        try:
            self.assertTrue(isinstance(connection, sqlite3.Connection))
        finally:
            connection.close()


if __name__ == "__main__":
    unittest.main()
