from __future__ import annotations

import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from app.services import scanner


class ScannerUniverseTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.path = Path(self.temp.name) / "scanner_universe.csv"
        self.patch = patch.object(scanner, "UNIVERSE_PATH", self.path)
        self.patch.start()

    def tearDown(self):
        self.patch.stop()
        self.temp.cleanup()

    def test_write_and_read_all_rows(self):
        scanner.write_universe([
            {"ticker": "pzu", "name": "PZU", "market": "gpw", "currency": "pln", "provider_ticker": "PZU.WA", "enabled": "1"},
            {"ticker": "nvda", "name": "NVIDIA", "market": "usa", "currency": "usd", "provider_ticker": "NVDA", "enabled": "0"},
        ])
        rows = scanner.read_universe_all()
        self.assertEqual([r["ticker"] for r in rows], ["PZU", "NVDA"])
        self.assertEqual(rows[1]["enabled"], "0")

    def test_read_universe_returns_only_enabled_rows(self):
        scanner.write_universe([
            {"ticker": "PZU", "name": "PZU", "market": "GPW", "currency": "PLN", "provider_ticker": "PZU.WA", "enabled": "1"},
            {"ticker": "NVDA", "name": "NVIDIA", "market": "USA", "currency": "USD", "provider_ticker": "NVDA", "enabled": "0"},
        ])
        rows = scanner.read_universe()
        self.assertEqual([r["ticker"] for r in rows], ["PZU"])

    def test_duplicate_ticker_is_rejected(self):
        with self.assertRaises(ValueError):
            scanner.write_universe([
                {"ticker": "PZU", "name": "PZU", "market": "GPW", "currency": "PLN", "provider_ticker": "PZU.WA", "enabled": "1"},
                {"ticker": "pzu", "name": "PZU 2", "market": "GPW", "currency": "PLN", "provider_ticker": "PZU.WA", "enabled": "1"},
            ])

    def test_missing_provider_is_rejected(self):
        with self.assertRaises(ValueError):
            scanner.write_universe([
                {"ticker": "ABC", "name": "ABC", "market": "GPW", "currency": "PLN", "provider_ticker": "", "enabled": "1"}
            ])


if __name__ == "__main__":
    unittest.main()
