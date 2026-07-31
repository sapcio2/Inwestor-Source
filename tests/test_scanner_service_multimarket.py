from __future__ import annotations

import sqlite3
import unittest
from unittest.mock import patch

from app.database.db import init_schema
from app.core.services.scanner_service import ScannerService


def insert_scan(
    connection: sqlite3.Connection,
    *,
    ticker: str,
    market: str,
    name: str,
    score: int,
) -> None:
    connection.execute(
        """
        INSERT INTO scanner_results(
            ticker,
            name,
            market,
            currency,
            provider_ticker,
            scan_time,
            price,
            ema20,
            ema50,
            ema200,
            rsi,
            macd,
            macd_signal,
            atr,
            volume_ratio,
            support,
            resistance,
            distance_support_pct,
            upside_resistance_pct,
            trend,
            score,
            scan_signal
        ) VALUES(
            ?, ?, ?, ?, ?, '2026-07-31T12:00:00',
            100, 99, 98, 90, 50, 1, 0.8, 2, 1.2,
            95, 110, 5, 10, 'WZROSTOWY', ?, 'OBSERWUJ / KUP'
        )
        """,
        (
            ticker,
            name,
            market,
            "PLN" if market == "GPW" else "USD",
            f"{ticker}.WA" if market == "GPW" else ticker,
            score,
        ),
    )


class ScannerServiceMultiMarketTests(unittest.TestCase):
    def setUp(self):
        self.connection = sqlite3.connect(":memory:")
        self.connection.row_factory = sqlite3.Row
        init_schema(self.connection)

        insert_scan(
            self.connection,
            ticker="BDX",
            market="GPW",
            name="Budimex",
            score=80,
        )
        insert_scan(
            self.connection,
            ticker="BDX",
            market="USA",
            name="Becton Dickinson",
            score=70,
        )
        insert_scan(
            self.connection,
            ticker="PZU",
            market="GPW",
            name="PZU",
            score=90,
        )
        self.connection.commit()

        self.connect_patch = patch(
            "app.core.services.scanner_service.connect",
            return_value=self.connection,
        )
        self.connect_patch.start()
        self.addCleanup(self.connect_patch.stop)

        self.service = ScannerService()

    def tearDown(self):
        try:
            self.connection.close()
        except sqlite3.ProgrammingError:
            pass

    def test_get_scan_by_market_returns_exact_instrument(self):
        result = self.service.get_scan(
            "BDX",
            market="GPW",
        )

        self.assertIsNotNone(result)
        self.assertEqual(result.name, "Budimex")
        self.assertEqual(result.identity, "GPW:BDX")

    def test_get_scan_without_market_is_safe_for_collision(self):
        result = self.service.get_scan("BDX")

        self.assertIsNone(result)

    def test_get_scan_without_market_keeps_backward_compatibility(self):
        result = self.service.get_scan("PZU")

        self.assertIsNotNone(result)
        self.assertEqual(result.name, "PZU")
        self.assertEqual(result.identity, "GPW:PZU")

    def test_get_scans_without_market_uses_identity_keys(self):
        result = self.service.get_scans(["BDX"])

        self.assertEqual(
            set(result),
            {"GPW:BDX", "USA:BDX"},
        )
        self.assertEqual(result["GPW:BDX"].name, "Budimex")
        self.assertEqual(
            result["USA:BDX"].name,
            "Becton Dickinson",
        )

    def test_get_scans_with_market_uses_ticker_keys(self):
        result = self.service.get_scans(
            ["BDX", "PZU"],
            market="GPW",
        )

        self.assertEqual(set(result), {"BDX", "PZU"})
        self.assertEqual(result["BDX"].name, "Budimex")

    def test_get_scans_by_identity_returns_requested_rows(self):
        result = self.service.get_scans_by_identity(
            [
                ("GPW", "BDX"),
                ("USA", "BDX"),
                ("USA", "MISSING"),
            ]
        )

        self.assertEqual(
            set(result),
            {"GPW:BDX", "USA:BDX"},
        )

    def test_get_latest_scans_can_filter_market(self):
        result = self.service.get_latest_scans(
            market="USA",
        )

        self.assertEqual(len(result), 1)
        self.assertEqual(result[0].identity, "USA:BDX")

    def test_get_latest_scans_orders_by_score(self):
        result = self.service.get_latest_scans()

        self.assertEqual(
            [snapshot.identity for snapshot in result],
            ["GPW:PZU", "GPW:BDX", "USA:BDX"],
        )


if __name__ == "__main__":
    unittest.main()
