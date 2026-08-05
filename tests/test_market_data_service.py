import sqlite3
import unittest
from unittest.mock import patch

from app.backend.market_data import market_data_status, normalize_scope, refresh_market_data


class MarketDataServiceTests(unittest.TestCase):
    def setUp(self):
        self.connection = sqlite3.connect(":memory:")
        self.connection.row_factory = sqlite3.Row
        self.connection.executescript("""
            CREATE TABLE quotes(ticker TEXT, quote_time TEXT);
            CREATE TABLE fx_rates(pair TEXT, quote_time TEXT);
            CREATE TABLE instruments(ticker TEXT, ticker_full TEXT, market TEXT, currency TEXT);
            CREATE TABLE watchlist(ticker TEXT, market TEXT, currency TEXT, enabled INTEGER);
        """)
        self.connection.execute("INSERT INTO instruments VALUES('AAA','AAA','GPW','PLN')")
        self.connection.execute("INSERT INTO quotes VALUES('AAA','2026-08-05T20:00:00')")
        self.connection.execute("INSERT INTO fx_rates VALUES('USDPLN','2026-08-05T20:00:00')")

    def tearDown(self):
        self.connection.close()

    def test_status_counts_targets_and_latest_times(self):
        result = market_data_status(self.connection)
        self.assertEqual(result["target_count"], 1)
        self.assertEqual(result["quote_count"], 1)
        self.assertEqual(result["targets_by_market"], [{"market": "GPW", "count": 1}])

    def test_refresh_passes_normalized_scope(self):
        with patch("app.backend.market_data.refresh_all") as refresh:
            refresh.return_value = {"targets": 4, "updated": 3, "failed": ["X"], "manual_snapshots": 2}
            result = refresh_market_data(self.connection, scope="gpw")
        refresh.assert_called_once_with(self.connection, market="GPW")
        self.assertEqual(result["scope"], "GPW")
        self.assertEqual(result["failed_count"], 1)

    def test_unknown_scope_is_rejected(self):
        with self.assertRaises(ValueError):
            normalize_scope("EU")
