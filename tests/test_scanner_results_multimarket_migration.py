from __future__ import annotations

import sqlite3
import unittest
from pathlib import Path

from app.database.db import init_schema
from app.database.migrations import TARGET_SCHEMA_VERSION, migrate


def create_required_settings_tables(
    connection: sqlite3.Connection,
) -> None:
    connection.executescript(
        """
        CREATE TABLE IF NOT EXISTS automation_settings (
            key TEXT PRIMARY KEY,
            value TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS analytics_settings (
            key TEXT PRIMARY KEY,
            value TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS valuation_settings (
            key TEXT PRIMARY KEY,
            value TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS capital_settings (
            key TEXT PRIMARY KEY,
            value TEXT NOT NULL
        );
        """
    )


def insert_result(
    connection: sqlite3.Connection,
    *,
    ticker: str,
    market: str,
    name: str,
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
            95, 110, 5, 10, 'WZROSTOWY', 75, 'OBSERWUJ / KUP'
        )
        """,
        (
            ticker,
            name,
            market,
            f"{ticker}.WA" if market.upper() == "GPW" else ticker,
        ),
    )


class ScannerResultsMultiMarketMigrationTests(unittest.TestCase):
    def test_target_version(self):
        self.assertEqual(TARGET_SCHEMA_VERSION, 408)

    def test_fresh_schema_accepts_same_ticker_on_two_markets(self):
        connection = sqlite3.connect(":memory:")
        connection.row_factory = sqlite3.Row
        self.addCleanup(connection.close)

        init_schema(connection)

        insert_result(
            connection,
            ticker="BDX",
            market="GPW",
            name="Budimex",
        )
        insert_result(
            connection,
            ticker="BDX",
            market="USA",
            name="Becton Dickinson",
        )

        rows = connection.execute(
            """
            SELECT market, ticker
            FROM scanner_results
            WHERE ticker = 'BDX'
            ORDER BY market
            """
        ).fetchall()

        self.assertEqual(
            [(row["market"], row["ticker"]) for row in rows],
            [("GPW", "BDX"), ("USA", "BDX")],
        )

    def test_fresh_schema_has_composite_primary_key(self):
        connection = sqlite3.connect(":memory:")
        connection.row_factory = sqlite3.Row
        self.addCleanup(connection.close)

        init_schema(connection)

        pk_rows = [
            row
            for row in connection.execute(
                'PRAGMA table_info("scanner_results")'
            ).fetchall()
            if row["pk"]
        ]
        pk_rows.sort(key=lambda row: row["pk"])

        self.assertEqual(
            [row["name"] for row in pk_rows],
            ["market", "ticker"],
        )

    def test_migration_405_is_safe_without_scanner_results_table(self):
        connection = sqlite3.connect(":memory:")
        connection.row_factory = sqlite3.Row
        self.addCleanup(connection.close)

        connection.execute(
            """
            CREATE TABLE schema_migrations (
                version INTEGER PRIMARY KEY,
                applied_at TEXT NOT NULL,
                description TEXT NOT NULL DEFAULT ''
            )
            """
        )
        connection.execute(
            """
            INSERT INTO schema_migrations(
                version,
                applied_at,
                description
            ) VALUES(404, '2026-07-31T12:00:00', 'test')
            """
        )
        create_required_settings_tables(connection)
        connection.commit()

        self.assertEqual(migrate(connection), 408)

        scanner_table = connection.execute(
            """
            SELECT name
            FROM sqlite_master
            WHERE type='table'
              AND name='scanner_results'
            """
        ).fetchone()

        self.assertIsNone(scanner_table)

        migration = connection.execute(
            """
            SELECT description
            FROM schema_migrations
            WHERE version = 405
            """
        ).fetchone()

        self.assertIsNotNone(migration)

    def test_migration_405_preserves_existing_result(self):
        connection = sqlite3.connect(":memory:")
        connection.row_factory = sqlite3.Row
        self.addCleanup(connection.close)

        connection.execute(
            """
            CREATE TABLE schema_migrations (
                version INTEGER PRIMARY KEY,
                applied_at TEXT NOT NULL,
                description TEXT NOT NULL DEFAULT ''
            )
            """
        )
        connection.execute(
            """
            INSERT INTO schema_migrations(
                version,
                applied_at,
                description
            ) VALUES(404, '2026-07-31T12:00:00', 'test')
            """
        )
        connection.execute(
            """
            CREATE TABLE scanner_results (
                ticker TEXT PRIMARY KEY,
                name TEXT NOT NULL,
                market TEXT NOT NULL,
                currency TEXT NOT NULL,
                provider_ticker TEXT NOT NULL,
                scan_time TEXT NOT NULL,
                price REAL NOT NULL,
                ema20 REAL NOT NULL,
                ema50 REAL NOT NULL,
                ema200 REAL NOT NULL,
                rsi REAL NOT NULL,
                macd REAL NOT NULL,
                macd_signal REAL NOT NULL,
                atr REAL NOT NULL,
                volume_ratio REAL NOT NULL,
                support REAL NOT NULL,
                resistance REAL NOT NULL,
                distance_support_pct REAL NOT NULL,
                upside_resistance_pct REAL NOT NULL,
                trend TEXT NOT NULL,
                score INTEGER NOT NULL,
                scan_signal TEXT NOT NULL
            )
            """
        )

        insert_result(
            connection,
            ticker="BDX",
            market="gpw",
            name="Budimex",
        )
        create_required_settings_tables(connection)
        connection.commit()

        self.assertEqual(migrate(connection), 408)

        row = connection.execute(
            """
            SELECT ticker, market, name
            FROM scanner_results
            WHERE ticker = 'BDX'
            """
        ).fetchone()

        self.assertIsNotNone(row)
        self.assertEqual(row["market"], "GPW")
        self.assertEqual(row["name"], "Budimex")

    def test_scanner_writer_uses_composite_conflict_target(self):
        source = Path(
            "app/services/scanner.py"
        ).read_text(encoding="utf-8")

        self.assertIn(
            "ON CONFLICT(market, ticker) DO UPDATE SET",
            source,
        )
        self.assertNotIn(
            "ON CONFLICT(ticker) DO UPDATE SET",
            source,
        )


if __name__ == "__main__":
    unittest.main()
