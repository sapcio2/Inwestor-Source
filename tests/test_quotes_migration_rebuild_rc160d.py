from __future__ import annotations

import sqlite3
import unittest

from app.database.migrations import migrate


class QuotesMigrationRebuildRC160dTests(unittest.TestCase):
    def _connection(self) -> sqlite3.Connection:
        connection = sqlite3.connect(":memory:")
        connection.row_factory = sqlite3.Row
        connection.execute(
            """
            CREATE TABLE schema_migrations (
                version INTEGER PRIMARY KEY,
                applied_at TEXT NOT NULL,
                description TEXT NOT NULL DEFAULT ''
            )
            """
        )
        # Start immediately before the Watchlist/quotes migration family.
        connection.execute(
            "INSERT INTO schema_migrations(version, applied_at, description) VALUES(401, '', '')"
        )
        connection.execute(
            "CREATE TABLE watchlist(ticker TEXT, market TEXT, group_name TEXT DEFAULT '')"
        )
        return connection

    def test_minimal_quotes_schema_is_rebuilt_with_defaults(self) -> None:
        connection = self._connection()
        connection.execute("CREATE TABLE quotes(ticker TEXT PRIMARY KEY, price REAL)")
        connection.execute("INSERT INTO quotes(ticker, price) VALUES('AAA', 12.5)")

        migrate(connection)

        columns = {
            row[1] for row in connection.execute("PRAGMA table_info(quotes)").fetchall()
        }
        self.assertEqual(
            columns,
            {"ticker", "provider_ticker", "quote_time", "price", "currency", "source"},
        )
        row = connection.execute("SELECT * FROM quotes WHERE ticker='AAA'").fetchone()
        self.assertIsNotNone(row)
        self.assertEqual(row["price"], 12.5)
        self.assertEqual(row["provider_ticker"], "")
        self.assertEqual(row["quote_time"], "")
        self.assertEqual(row["currency"], "")
        self.assertEqual(row["source"], "MIGRATION_403")
        connection.close()

    def test_complete_quotes_schema_preserves_values(self) -> None:
        connection = self._connection()
        connection.execute(
            """
            CREATE TABLE quotes(
                ticker TEXT PRIMARY KEY,
                provider_ticker TEXT,
                quote_time TEXT,
                price REAL,
                currency TEXT,
                source TEXT
            )
            """
        )
        connection.execute(
            "INSERT INTO quotes VALUES('AAA', 'AAA.WA', '2026-08-06', 12.5, 'PLN', 'TEST')"
        )

        migrate(connection)

        row = connection.execute("SELECT * FROM quotes WHERE ticker='AAA'").fetchone()
        self.assertEqual(dict(row), {
            "ticker": "AAA",
            "provider_ticker": "AAA.WA",
            "quote_time": "2026-08-06",
            "price": 12.5,
            "currency": "PLN",
            "source": "TEST",
        })
        connection.close()


if __name__ == "__main__":
    unittest.main()
