from pathlib import Path
import sqlite3
import unittest

from app.database.db import init_schema
from app.services.backtest import _provider_symbol


def insert_scan(
    connection: sqlite3.Connection,
    *,
    ticker: str,
    market: str,
    name: str,
    provider_ticker: str,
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
            ?, ?, ?, 'PLN', ?, '2026-07-31T12:00:00',
            100, 99, 98, 90, 50, 1, 0.8, 2, 1.2,
            95, 110, 5, 10, 'WZROSTOWY', 70, 'OBSERWUJ'
        )
        """,
        (
            ticker,
            name,
            market,
            provider_ticker,
        ),
    )


class FinalScannerAuditFixesTests(unittest.TestCase):
    def test_alerts_join_scanner_by_market_and_ticker(self):
        source = Path(
            "app/services/alerts.py"
        ).read_text(encoding="utf-8")

        self.assertIn(
            "ON UPPER(s.ticker)=UPPER(c.ticker)",
            source,
        )
        self.assertIn(
            "AND UPPER(s.market)=UPPER(c.market)",
            source,
        )
        self.assertNotIn(
            "LEFT JOIN scanner_results s ON s.ticker=c.ticker",
            source,
        )

    def test_backtest_resolves_exact_market_collision(self):
        connection = sqlite3.connect(":memory:")
        connection.row_factory = sqlite3.Row
        self.addCleanup(connection.close)

        init_schema(connection)

        insert_scan(
            connection,
            ticker="BDX",
            market="GPW",
            name="Budimex",
            provider_ticker="BDX.WA",
        )
        insert_scan(
            connection,
            ticker="BDX",
            market="USA",
            name="Becton Dickinson",
            provider_ticker="BDX",
        )

        gpw = _provider_symbol(
            connection,
            "BDX",
            "GPW",
        )
        usa = _provider_symbol(
            connection,
            "BDX",
            "USA",
        )

        self.assertEqual(gpw, ("BDX.WA", "Budimex"))
        self.assertEqual(usa, ("BDX", "Becton Dickinson"))

    def test_backtest_does_not_choose_ambiguous_scan_without_market(self):
        connection = sqlite3.connect(":memory:")
        connection.row_factory = sqlite3.Row
        self.addCleanup(connection.close)

        init_schema(connection)

        insert_scan(
            connection,
            ticker="ZZZ",
            market="GPW",
            name="GPW company",
            provider_ticker="ZZZ.WA",
        )
        insert_scan(
            connection,
            ticker="ZZZ",
            market="USA",
            name="USA company",
            provider_ticker="ZZZ",
        )

        with self.assertRaises(ValueError):
            _provider_symbol(
                connection,
                "ZZZ",
            )

    def test_backtest_keeps_unique_ticker_compatibility(self):
        connection = sqlite3.connect(":memory:")
        connection.row_factory = sqlite3.Row
        self.addCleanup(connection.close)

        init_schema(connection)

        insert_scan(
            connection,
            ticker="PZU",
            market="GPW",
            name="PZU",
            provider_ticker="PZU.WA",
        )

        self.assertEqual(
            _provider_symbol(connection, "PZU"),
            ("PZU.WA", "PZU"),
        )

    def test_scanner_service_marketless_bulk_read_is_intentional(self):
        source = Path(
            "app/core/services/scanner_service.py"
        ).read_text(encoding="utf-8")

        self.assertIn(
            "Gdy rynek nie został podany, kluczami są pełne tożsamości",
            source,
        )
        self.assertIn(
            'instrument_key(\n'
            '                    row["ticker"],\n'
            '                    row["market"],',
            source,
        )


if __name__ == "__main__":
    unittest.main()
