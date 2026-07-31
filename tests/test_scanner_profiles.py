import unittest
from unittest.mock import patch

from app.services.scanner import (
    SCAN_PROFILE_ALL,
    SCAN_PROFILE_GPW,
    SCAN_PROFILE_USA,
    SCAN_PROFILE_WATCHLIST,
    get_scan_profile_names,
    resolve_scan_universe,
    scan_profile_size,
)


class DummyWatchlistItem:
    def __init__(self, ticker, name, market, currency):
        self.ticker = ticker
        self.name = name
        self.market = market
        self.currency = currency


class ScannerProfilesTests(unittest.TestCase):
    def test_profile_names_include_core_profiles_and_groups(self):
        names = get_scan_profile_names()
        self.assertEqual(names[0], SCAN_PROFILE_ALL)
        self.assertIn(SCAN_PROFILE_GPW, names)
        self.assertIn(SCAN_PROFILE_USA, names)
        self.assertIn("WIG20", names)
        self.assertIn("NASDAQ100", names)
        self.assertEqual(names[-1], SCAN_PROFILE_WATCHLIST)

    @patch("app.services.scanner.read_universe")
    def test_all_profile_uses_enabled_universe(self, read_universe):
        expected = [{
            "ticker": "PZU",
            "name": "PZU",
            "market": "GPW",
            "currency": "PLN",
            "provider_ticker": "PZU.WA",
        }]
        read_universe.return_value = expected
        self.assertEqual(resolve_scan_universe(SCAN_PROFILE_ALL), expected)

    @patch("app.services.scanner.read_universe")
    def test_market_profile_filters_universe(self, read_universe):
        read_universe.return_value = [
            {"ticker": "PZU", "name": "PZU", "market": "GPW", "currency": "PLN", "provider_ticker": "PZU.WA"},
            {"ticker": "NVDA", "name": "NVIDIA", "market": "USA", "currency": "USD", "provider_ticker": "NVDA"},
        ]
        rows = resolve_scan_universe(SCAN_PROFILE_GPW)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["ticker"], "PZU")

    def test_group_profile_uses_registry(self):
        rows = resolve_scan_universe("WIG20")
        self.assertEqual(len(rows), 20)
        self.assertTrue(any(row["ticker"] == "PZU" for row in rows))
        self.assertTrue(all(row["market"] == "GPW" for row in rows))

    @patch("app.services.scanner.WatchlistService")
    def test_watchlist_profile_uses_active_items(self, service_class):
        service_class.return_value.get_items.return_value = [
            DummyWatchlistItem("NVDA", "NVIDIA", "USA", "USD")
        ]
        rows = resolve_scan_universe(SCAN_PROFILE_WATCHLIST)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["provider_ticker"], "NVDA")
        service_class.return_value.get_items.assert_called_once_with(enabled_only=True)

    @patch("app.services.scanner.resolve_scan_universe")
    def test_profile_size_uses_resolved_universe(self, resolve):
        resolve.return_value = [{}, {}, {}]
        self.assertEqual(scan_profile_size("Test"), 3)


if __name__ == "__main__":
    unittest.main()
