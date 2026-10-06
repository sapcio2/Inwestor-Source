from __future__ import annotations

import sqlite3
import unittest

from app.database.db import init_schema
from app.database.migrations import TARGET_SCHEMA_VERSION, migrate


def create_required_settings_tables(connection: sqlite3.Connection) -> None:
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


def create_legacy_watchlist(connection: sqlite3.Connection) -> None:
    connection.executescript(
        """
        CREATE TABLE watchlist (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            ticker TEXT NOT NULL UNIQUE,
            name TEXT NOT NULL DEFAULT '',
            market TEXT NOT NULL DEFAULT '',
            currency TEXT NOT NULL DEFAULT '',
            buy1 REAL,
            buy2 REAL,
            buy3 REAL,
            stop_loss REAL,
            take_profit REAL,
            target_weight REAL,
            notes TEXT NOT NULL DEFAULT '',
            enabled INTEGER NOT NULL DEFAULT 1,
            group_name TEXT NOT NULL DEFAULT '',
            fair_value REAL,
            fair_value_source TEXT NOT NULL DEFAULT '',
            sector TEXT NOT NULL DEFAULT '',
            index_name TEXT NOT NULL DEFAULT ''
        );
        """
    )


class WatchlistMultiMarketMigrationTests(unittest.TestCase):
    def test_target_version(self):
        self.assertEqual(TARGET_SCHEMA_VERSION, 409)

    def test_fresh_schema_accepts_same_ticker_on_two_markets(self):
        connection = sqlite3.connect(":memory:")
        connection.row_factory = sqlite3.Row
        self.addCleanup(connection.close)

        init_schema(connection)

        connection.execute(
            """
            INSERT INTO watchlist(ticker,name,market,currency)
            VALUES('BDX','Budimex','GPW','PLN')
            """
        )
        connection.execute(
            """
            INSERT INTO watchlist(ticker,name,market,currency)
            VALUES('BDX','Becton Dickinson','USA','USD')
            """
        )

        rows = connection.execute(
            """
            SELECT market,ticker,name
            FROM watchlist
            WHERE ticker='BDX'
            ORDER BY market
            """
        ).fetchall()

        self.assertEqual(
            [(row["market"], row["ticker"], row["name"]) for row in rows],
            [
                ("GPW", "BDX", "Budimex"),
                ("USA", "BDX", "Becton Dickinson"),
            ],
        )

    def test_fresh_schema_has_composite_unique_constraint(self):
        connection = sqlite3.connect(":memory:")
        connection.row_factory = sqlite3.Row
        self.addCleanup(connection.close)

        init_schema(connection)

        unique_columns = []
        for index in connection.execute(
            'PRAGMA index_list("watchlist")'
        ).fetchall():
            if not index["unique"]:
                continue
            unique_columns.append(
                [
                    row["name"]
                    for row in connection.execute(
                        f'PRAGMA index_info("{index["name"]}")'
                    ).fetchall()
                ]
            )

        self.assertIn(["market", "ticker"], unique_columns)
        self.assertNotIn(["ticker"], unique_columns)

    def test_migration_407_preserves_all_fields(self):
        connection = sqlite3.connect(":memory:")
        connection.row_factory = sqlite3.Row
        self.addCleanup(connection.close)

        connection.executescript(
            """
            CREATE TABLE schema_migrations (
                version INTEGER PRIMARY KEY,
                applied_at TEXT NOT NULL,
                description TEXT NOT NULL DEFAULT ''
            );
            INSERT INTO schema_migrations(version,applied_at,description)
            VALUES(405,'2026-07-31T12:00:00','before 407');
            """
        )
        create_legacy_watchlist(connection)
        create_required_settings_tables(connection)

        connection.execute(
            """
            INSERT INTO watchlist(
                ticker,name,market,currency,buy1,buy2,buy3,
                stop_loss,take_profit,target_weight,notes,enabled,
                group_name,fair_value,fair_value_source,sector,index_name
            )
            VALUES(
                'bdx','Budimex','gpw','pln',600,570,540,
                515,720,10,'plan inwestora',1,
                'WIG20',650,'MANUAL','Industrials','WIG20'
            )
            """
        )
        connection.commit()

        self.assertEqual(migrate(connection), 409)

        row = connection.execute(
            """
            SELECT *
            FROM watchlist
            WHERE market='GPW' AND ticker='BDX'
            """
        ).fetchone()

        self.assertIsNotNone(row)
        self.assertEqual(row["currency"], "PLN")
        self.assertEqual(row["buy1"], 600)
        self.assertEqual(row["buy2"], 570)
        self.assertEqual(row["buy3"], 540)
        self.assertEqual(row["stop_loss"], 515)
        self.assertEqual(row["take_profit"], 720)
        self.assertEqual(row["target_weight"], 10)
        self.assertEqual(row["notes"], "plan inwestora")
        self.assertEqual(row["group_name"], "WIG20")
        self.assertEqual(row["fair_value"], 650)
        self.assertEqual(row["fair_value_source"], "MANUAL")
        self.assertEqual(row["sector"], "Industrials")
        self.assertEqual(row["index_name"], "WIG20")

    def test_migration_407_is_safe_without_watchlist_table(self):
        connection = sqlite3.connect(":memory:")
        connection.row_factory = sqlite3.Row
        self.addCleanup(connection.close)

        connection.executescript(
            """
            CREATE TABLE schema_migrations (
                version INTEGER PRIMARY KEY,
                applied_at TEXT NOT NULL,
                description TEXT NOT NULL DEFAULT ''
            );
            INSERT INTO schema_migrations(version,applied_at,description)
            VALUES(405,'2026-07-31T12:00:00','before 407');
            """
        )
        create_required_settings_tables(connection)
        connection.commit()

        self.assertEqual(migrate(connection), 409)

        table = connection.execute(
            """
            SELECT name
            FROM sqlite_master
            WHERE type='table' AND name='watchlist'
            """
        ).fetchone()
        self.assertIsNone(table)


if __name__ == "__main__":
    unittest.main()
