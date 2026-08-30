from __future__ import annotations
import unittest
from app.services.historical_prices import _normalize_yahoo_provider_ticker

class HA7e1HistoricalTickerAliasTests(unittest.TestCase):
    def test_googc_maps_to_goog(self):
        self.assertEqual(_normalize_yahoo_provider_ticker("", ticker="GOOGC", market="USA"), "GOOG")
        self.assertEqual(_normalize_yahoo_provider_ticker("GOOGC.US", ticker="GOOGC", market="USA"), "GOOG")
    def test_googl_is_unchanged(self):
        self.assertEqual(_normalize_yahoo_provider_ticker("", ticker="GOOGL", market="USA"), "GOOGL")
        self.assertEqual(_normalize_yahoo_provider_ticker("GOOGL.US", ticker="GOOGL", market="USA"), "GOOGL")
    def test_existing_rules_unchanged(self):
        self.assertEqual(_normalize_yahoo_provider_ticker("NVDA.US", ticker="NVDA", market="USA"), "NVDA")
        self.assertEqual(_normalize_yahoo_provider_ticker("", ticker="ATG", market="GPW"), "ATG.WA")
if __name__ == "__main__": unittest.main()
