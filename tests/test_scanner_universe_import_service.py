import unittest

from app.core.instrument_identity import instrument_key
from app.core.services.scanner_universe_import_service import (
    default_provider_ticker,
    import_group,
    import_watchlist,
    merge_companies,
)


class DummyCompany:
    def __init__(self, ticker, name, market, currency):
        self.ticker = ticker
        self.name = name
        self.market = market
        self.currency = currency


class ScannerUniverseImportServiceTests(unittest.TestCase):
    def test_provider_ticker_for_gpw(self):
        self.assertEqual(
            default_provider_ticker("pzu", "gpw"),
            "PZU.WA",
        )

    def test_provider_ticker_for_usa(self):
        self.assertEqual(
            default_provider_ticker("nvda", "usa"),
            "NVDA",
        )

    def test_merge_adds_missing_company(self):
        rows = []

        result = merge_companies(
            rows,
            [DummyCompany("PZU", "PZU", "GPW", "PLN")],
            source_name="Test",
        )

        self.assertEqual(result.added, 1)
        self.assertEqual(result.existing, 0)
        self.assertEqual(result.total, 1)
        self.assertEqual(rows[0]["provider_ticker"], "PZU.WA")
        self.assertEqual(rows[0]["enabled"], "1")

    def test_merge_preserves_existing_manual_row(self):
        rows = [
            {
                "ticker": "PZU",
                "name": "Moja nazwa",
                "market": "GPW",
                "currency": "PLN",
                "provider_ticker": "MANUAL.PZU",
                "enabled": "0",
            }
        ]

        result = merge_companies(
            rows,
            [DummyCompany("pzu", "PZU", "gpw", "PLN")],
            source_name="Test",
        )

        self.assertEqual(result.added, 0)
        self.assertEqual(result.existing, 1)
        self.assertEqual(rows[0]["name"], "Moja nazwa")
        self.assertEqual(rows[0]["provider_ticker"], "MANUAL.PZU")
        self.assertEqual(rows[0]["enabled"], "0")

    def test_import_group_uses_registry(self):
        rows = []

        result = import_group(rows, "WIG20")

        self.assertEqual(result.source_name, "WIG20")
        self.assertEqual(result.added, 20)
        self.assertEqual(len(rows), 20)
        self.assertTrue(
            any(
                row["ticker"] == "PZU"
                and row["market"] == "GPW"
                for row in rows
            )
        )

    def test_second_group_import_does_not_duplicate(self):
        rows = []

        first = import_group(rows, "WIG20")
        second = import_group(rows, "WIG20")

        self.assertEqual(first.added, 20)
        self.assertEqual(second.added, 0)
        self.assertEqual(second.existing, 20)
        self.assertEqual(len(rows), 20)

    def test_import_watchlist_adds_active_items_passed_by_caller(self):
        rows = []
        items = [
            DummyCompany("NVDA", "NVIDIA", "USA", "USD"),
            DummyCompany("PZU", "PZU", "GPW", "PLN"),
        ]

        result = import_watchlist(rows, items)

        self.assertEqual(result.source_name, "Aktywna Watchlista")
        self.assertEqual(result.added, 2)
        self.assertEqual(len(rows), 2)

    def test_same_ticker_from_different_markets_can_coexist(self):
        rows = [
            {
                "ticker": "BDX",
                "name": "Budimex",
                "market": "GPW",
                "currency": "PLN",
                "provider_ticker": "BDX.WA",
                "enabled": "1",
            }
        ]

        result = merge_companies(
            rows,
            [
                DummyCompany(
                    "BDX",
                    "Becton Dickinson",
                    "USA",
                    "USD",
                )
            ],
            source_name="S&P500",
        )

        self.assertEqual(result.added, 1)
        self.assertEqual(result.existing, 0)
        self.assertEqual(len(rows), 2)
        self.assertEqual(
            {
                instrument_key(row["ticker"], row["market"])
                for row in rows
            },
            {"GPW:BDX", "USA:BDX"},
        )

    def test_same_ticker_and_same_market_is_existing(self):
        rows = [
            {
                "ticker": "PEP",
                "name": "PepsiCo",
                "market": "USA",
                "currency": "USD",
                "provider_ticker": "PEP",
                "enabled": "1",
            }
        ]

        result = merge_companies(
            rows,
            [DummyCompany("pep", "PepsiCo", "usa", "USD")],
            source_name="Dividend",
        )

        self.assertEqual(result.added, 0)
        self.assertEqual(result.existing, 1)
        self.assertEqual(len(rows), 1)

    def test_instrument_key_distinguishes_markets(self):
        self.assertNotEqual(
            instrument_key("BDX", "GPW"),
            instrument_key("BDX", "USA"),
        )


if __name__ == "__main__":
    unittest.main()
